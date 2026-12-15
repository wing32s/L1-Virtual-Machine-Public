"""Every register of the home machines' chips, and what L1 does with it
(the design record, part 2, decisions D1-D3).

The chips themselves are l1_contract.CHIPS (index, homes, base, size,
library); this is each register's class, by its offset from the chip's base:

  mapped     a portable service does what the register does (a color, a
             voice, a joystick line)
  shadowed   read back as written, with no effect anywhere: it has none a
             program can see off its home (a data direction, a timer latch)
  declared   shadowed, with a declared difference: the effect is the home's
             alone (the screen's origin), or a read is made up (a raster
             line from the clock)
  unmapped   no portable service yet (sprites shown, a bitmap mode): a
             program that uses it stays home (refused off home, as before)

A register may also fix some bits (`fixed`: mask, value, for every home or
by home): a constant POKE whose bits under the mask differ is unmapped, so
the program stays home (POKE 53265,59: the bitmap mode); a value worked out
while the program runs is checked by the chip's library then. Registers
whose effect needs an unmapped one are shadowed: a sprite's position shows
nothing while no sprite is enabled, and enabling one is unmapped.

the toolchain writes these, with l1_contract.CHIPS, to
spec/idioms/ (LSR 1); edit this file, not those. Data only.
"""

CLASSES = ('mapped', 'shadowed', 'declared', 'unmapped')


def reg(name, cls, about, fixed=None):
    return dict(name=name, cls=cls, about=about, fixed=fixed)


def _via(port_a, port_b, timer1, extra=None):
    """A 6522 VIA's sixteen registers, as the VIC-20 wires each one."""
    regs = {
        0: port_b,
        1: port_a,
        2: reg('DDRB', 'shadowed', 'port B data direction'),
        3: reg('DDRA', 'shadowed', 'port A data direction'),
        4: reg('T1C-L', 'declared', 'timer 1 counter, low: reads count down from the clock'),
        5: reg('T1C-H', 'declared', 'timer 1 counter, high: reads count down from the clock'),
        6: reg('T1L-L', timer1[0], 'timer 1 latch, low' + timer1[1]),
        7: reg('T1L-H', timer1[0], 'timer 1 latch, high' + timer1[1]),
        8: reg('T2C-L', 'declared', 'timer 2 counter, low: reads count down from the clock'),
        9: reg('T2C-H', 'declared', 'timer 2 counter, high: reads count down from the clock'),
        10: reg('SR', 'shadowed', 'shift register'),
        11: reg('ACR', 'shadowed', 'auxiliary control: the timers\' modes'),
        12: reg('PCR', 'shadowed', 'peripheral control: CA2 and CB2'),
        13: reg('IFR', 'shadowed', 'interrupt flags'),
        14: reg('IER', 'shadowed', 'interrupt enable'),
        15: dict(port_a, name='ORA*', about=port_a['about'] + ' (without the handshake)'),
    }
    regs.update(extra or {})
    return regs


REGISTERS = {
    # the VIC-20's VIC (6560 NTSC / 6561 PAL), $9000-$900F
    'vic': {
        0: reg('HORIZONTAL', 'declared', 'interlace and the screen\'s horizontal origin: the home\'s screen only'),
        1: reg('VERTICAL', 'declared', 'the screen\'s vertical origin: the home\'s screen only'),
        2: reg('COLUMNS', 'declared', 'the columns, and bit 7 the screen\'s address bit 9: the home\'s screen only',
               fixed={'vic20': (0x80, 0x80), 'vic20-8k': (0x80, 0x00)}),
        3: reg('ROWS', 'declared', 'the rows and 8x16 characters; bit 7 the raster\'s bit 0, from its counter'),
        4: reg('RASTER', 'declared', 'the raster line\'s bits 8-1: a counter each read steps (0-260, NTSC\'s '
               '261 lines), so a loop waiting for a line ends'),
        5: reg('MEMORY', 'declared', 'the screen and character memory: the character base 0 (upper case) and 2 '
               '(lower case) are the text case; any other goes to the glyph shadow (decision 1)',
               fixed={'vic20': (0xF0, 0xF0), 'vic20-8k': (0xF0, 0xC0)}),
        6: reg('PEN-X', 'shadowed', 'the light pen\'s horizontal position'),
        7: reg('PEN-Y', 'shadowed', 'the light pen\'s vertical position'),
        8: reg('POT-X', 'mapped', 'paddle X: CP_GETPOT'),
        9: reg('POT-Y', 'mapped', 'paddle Y: CP_GETPOT'),
        10: reg('BASS', 'mapped', 'voice 1, the bass: bit 7 on, bits 0-6 its pitch (a held tone)'),
        11: reg('ALTO', 'mapped', 'voice 2, the alto: bit 7 on, bits 0-6 its pitch (a held tone)'),
        12: reg('SOPRANO', 'mapped', 'voice 3, the soprano: bit 7 on, bits 0-6 its pitch (a held tone)'),
        13: reg('NOISE', 'mapped', 'the noise voice: bit 7 on, bits 0-6 its pitch'),
        14: reg('VOLUME', 'mapped', 'bits 0-3 the volume; bits 4-7 the auxiliary color, shadowed (a '
                'multicolor character mode)'),
        15: reg('COLORS', 'mapped', 'bits 4-7 the background, bits 0-2 the border: colors through the vic '
                'palette; bit 3 (reverse mode) shadowed'),
    },
    # the VIC-20's VIA 1, $9110-$911F
    'via1': _via(
        port_a=reg('ORA', 'mapped', 'port A: bits 2-5 the joystick\'s up, down, left and fire (CP_GETLINES); '
                   'the serial bus and cassette bits shadowed'),
        port_b=reg('ORB', 'shadowed', 'port B: the user port'),
        timer1=('shadowed', ' (RS-232\'s)')),
    # the VIC-20's VIA 2, $9120-$912F
    'via2': _via(
        port_a=reg('ORA', 'unmapped', 'port A: the keyboard matrix\'s rows (a program scanning the keys)'),
        port_b=reg('ORB', 'mapped', 'port B: bit 7 the joystick\'s right while its direction is input '
                   '(CP_GETLINES); the keyboard\'s columns shadowed'),
        timer1=('declared', ': the 60 Hz interrupt\'s rate, which the clock keeps')),
    # the C64's VIC-II (6567 NTSC / 6569 PAL), $D000-$D02E
    'vic2': (
        {k: reg(f'S{k // 2}{"XY"[k % 2]}', 'shadowed', f'sprite {k // 2}\'s {"XY"[k % 2]} position: no sprite '
                'is shown while none is enabled') for k in range(16)}
        | {
            16: reg('SX-MSB', 'shadowed', 'the sprites\' X position bit 8'),
            17: reg('CONTROL1', 'declared', 'bits 0-2 the vertical scroll, bit 3 24 or 25 rows, bit 4 the screen '
                    'blanked: the home\'s screen only; bit 7 the raster\'s bit 8, from its counter; bits 5 '
                    '(bitmap) and 6 (extended color) unmapped', fixed=(0x60, 0x00)),
            18: reg('RASTER', 'declared', 'the raster line, a counter each read steps (0-262), so a loop waiting '
                    'for a line ends; a write (the raster interrupt\'s line) shadowed'),
            19: reg('PEN-X', 'shadowed', 'the light pen\'s X'),
            20: reg('PEN-Y', 'shadowed', 'the light pen\'s Y'),
            21: reg('SPRITES', 'unmapped', 'the sprites enabled: 0 (none) is shadowed, any other is unmapped '
                    'until the sprites\' service (item g)', fixed=(0xFF, 0x00)),
            22: reg('CONTROL2', 'declared', 'bits 0-2 the horizontal scroll, bit 3 38 or 40 columns: the home\'s '
                    'screen only; bit 4 (multicolor) unmapped', fixed=(0x10, 0x00)),
            23: reg('SY-EXPAND', 'shadowed', 'the sprites\' vertical expansion'),
            24: reg('MEMORY', 'declared', 'bits 1-3 the character base: 2 (upper case) and 3 (lower case) are the '
                    'text case, any other goes to the glyph shadow (decision 1); bits 4-7 the screen, fixed at '
                    '$0400', fixed=(0xF0, 0x10)),
            25: reg('IRQ', 'shadowed', 'the interrupt flags'),
            26: reg('IRQ-ENABLE', 'shadowed', 'the interrupts enabled (a handler needs machine code: a SYS)'),
            27: reg('PRIORITY', 'shadowed', 'the sprites\' priority'),
            28: reg('S-MULTICOLOR', 'shadowed', 'the sprites\' multicolor mode'),
            29: reg('SX-EXPAND', 'shadowed', 'the sprites\' horizontal expansion'),
            30: reg('S-S-HIT', 'shadowed', 'the sprite-sprite collisions: read only, 0 while no sprite is shown'),
            31: reg('S-B-HIT', 'shadowed', 'the sprite-background collisions: read only, 0 while no sprite is '
                    'shown'),
            32: reg('BORDER', 'mapped', 'the border\'s color, through the vic2 palette'),
            33: reg('BACKGROUND', 'mapped', 'the background\'s color, through the vic2 palette'),
            34: reg('BACKGROUND1', 'shadowed', 'background 1: seen only in a multicolor or extended color mode'),
            35: reg('BACKGROUND2', 'shadowed', 'background 2: seen only in a multicolor or extended color mode'),
            36: reg('BACKGROUND3', 'shadowed', 'background 3: seen only in the extended color mode'),
            37: reg('S-MULTI0', 'shadowed', 'the sprites\' multicolor 0'),
            38: reg('S-MULTI1', 'shadowed', 'the sprites\' multicolor 1'),
        }
        | {39 + k: reg(f'S{k}-COLOR', 'shadowed', f'sprite {k}\'s color') for k in range(8)}),
    # the C64's SID (6581), $D400-$D41C
    'sid': (
        {7 * v + k: r for v in range(3) for k, r in {
            0: reg(f'V{v + 1}-FREQ-L', 'mapped', f'voice {v + 1}\'s frequency, low (the sid pitch unit)'),
            1: reg(f'V{v + 1}-FREQ-H', 'mapped', f'voice {v + 1}\'s frequency, high'),
            2: reg(f'V{v + 1}-PULSE-L', 'declared', f'voice {v + 1}\'s pulse width, low: a pulse wave plays square'),
            3: reg(f'V{v + 1}-PULSE-H', 'declared', f'voice {v + 1}\'s pulse width, high (bits 0-3): a pulse wave '
                   'plays square'),
            4: reg(f'V{v + 1}-CONTROL', 'mapped', f'voice {v + 1}\'s gate (bit 0: the held tone on and off) and '
                   'waveform (bits 4-7: SND_TIMBRE, a change during a note heard from the next); sync and ring '
                   'modulation (bits 1-2) a declared difference, played plain'),
            5: reg(f'V{v + 1}-AD', 'mapped', f'voice {v + 1}\'s attack and decay'),
            6: reg(f'V{v + 1}-SR', 'mapped', f'voice {v + 1}\'s sustain and release'),
        }.items()}
        | {
            21: reg('CUTOFF-L', 'mapped', 'the filter\'s cutoff, bits 0-2'),
            22: reg('CUTOFF-H', 'mapped', 'the filter\'s cutoff, bits 3-10'),
            23: reg('RESONANCE', 'mapped', 'bits 4-7 the resonance; bits 0-2 the voices filtered'),
            24: reg('VOLUME', 'mapped', 'bits 0-3 the volume; bits 4-6 the filter\'s mode; bit 7 voice 3 off, a '
                    'declared difference (it still sounds)'),
            25: reg('POT-X', 'mapped', 'paddle X: CP_GETPOT, control port 1\'s'),
            26: reg('POT-Y', 'mapped', 'paddle Y: CP_GETPOT, control port 1\'s'),
            27: reg('OSC3', 'declared', 'voice 3\'s waveform output: a random number while it plays noise, else a '
                    'counter each read steps'),
            28: reg('ENV3', 'declared', 'voice 3\'s envelope output: its sustain level while its gate is on, else 0'),
        }),
    # the C64's CIA 1 (6526), $DC00-$DC0F
    'cia1': {
        0: reg('PRA', 'mapped', 'port A: its latch where DDRA is output, 1 where input, 0 where joystick 2 pulls '
               'a line low (CP_GETLINES): 127 idle, as the KERNAL leaves it; written, the keyboard\'s columns'),
        1: reg('PRB', 'mapped', 'port B: likewise, with joystick 1 (CP_GETLINES); the keyboard matrix\'s rows '
               'read as no key, a declared difference'),
        2: reg('DDRA', 'shadowed', 'port A data direction ($FF, as the KERNAL leaves it)'),
        3: reg('DDRB', 'shadowed', 'port B data direction (0)'),
        4: reg('TA-L', 'declared', 'timer A, low: running, each read steps it down by a fixed amount, wrapping '
               'at its latch (its value within a jiffy can\'t be known off home); written, the latch'),
        5: reg('TA-H', 'declared', 'timer A, high: as TA-L; written, the latch, and the counter while stopped'),
        6: reg('TB-L', 'declared', 'timer B, low: stopped at $04FF (as after a disk load); started, as timer A'),
        7: reg('TB-H', 'declared', 'timer B, high: as TB-L; written while stopped, the counter too'),
        8: reg('TOD-10TH', 'declared', 'the time of day, tenths: a write starts it, a read ends the latch hours '
               'began; it runs at L1\'s clock (TI_WORD), the 50/60 Hz bit shadowed'),
        9: reg('TOD-SEC', 'declared', 'the time of day, seconds (BCD), as tenths'),
        10: reg('TOD-MIN', 'declared', 'the time of day, minutes (BCD), as tenths'),
        11: reg('TOD-HR', 'declared', 'the time of day, hours (BCD, 1-12, bit 7 PM): from reset 1:00:00.0, '
                'stopped; a write stops it, and 12 flips AM and PM (the 6526\'s quirk); a read latches all four'),
        12: reg('SDR', 'shadowed', 'the serial data register'),
        13: reg('ICR', 'declared', 'the interrupt control: written, the mask (shadowed: it doesn\'t stop the '
                'target\'s clock or keys); read, timer A\'s flag when its interrupt is masked and a jiffy has '
                'passed, cleared by the read'),
        14: reg('CRA', 'shadowed', 'timer A\'s control (1: running), bit 4 a force load'),
        15: reg('CRB', 'shadowed', 'timer B\'s control (8: one-shot, stopped), bit 4 a force load, bit 7 the '
                'alarm (shadowed, never firing)'),
    },
}


REGISTERS['vicink'] = {
    0: reg('COLOR', 'mapped', 'the cursor color, 646: written, the target\'s text color (its nearest) and the '
           'ink\'s auxiliary value, the whole byte; read, the ink, GFX_GETCELL\'s what 3 (a color code printed '
           'since is seen)'),
}

# A home's screen and color RAM: one class for every cell (l1_contract.CHIPS 'cells'), each cell
# the same, so not a register each
CELLS = {
    'vicscreen': reg('CELL', 'mapped', 'a screen code: GFX_SETCELL and GFX_GETCELL through SCREEN_TO_NATIVE and '
                     'SCREEN_FROM_NATIVE (the home\'s screen set, the object\'s case); the cell\'s color and '
                     'auxiliary value kept; past the screen, dropped and read as a space'),
    'viccolor': reg('CELL', 'mapped', 'a color nibble: the shown color its low three bits\' nearest, the auxiliary '
                    'value the whole nibble (bit 3, multicolor, kept as state; its rendering deferred); read, '
                    'the nibble, its upper four bits 1s as the runners\' VIC-20 reads them (a real VIC-20\'s '
                    'float: declared); past the screen, dropped and read as 240 (0, its upper bits 1s)'),
}


REGISTERS['vicmemtop'] = {
    0: reg('FRETOP+1', 'declared', '52, the bottom of strings, high byte: written, nothing off home (L1 places and '
           'protects the program\'s font itself, so lowering it protects nothing there; not a rule for memory-top '
           'changes generally); read, what was written, else 30 as an unexpanded VIC-20 has it'),
    1: reg('FRESPC', 'unmapped', '53, the string pointer, low byte'),
    2: reg('FRESPC+1', 'unmapped', '54, the string pointer, high byte'),
    3: reg('MEMSIZ', 'unmapped', '55, the top of memory, low byte'),
    4: reg('MEMSIZ+1', 'declared', '56, the top of memory, high byte: written, nothing off home, as 52; read, what '
           'was written, else 30 as an unexpanded VIC-20 has it'),
}

# The VIC-20's keyboard queue (the design record and 3)
REGISTERS['vickeyn'] = {
    0: reg('NDX', 'mapped', '198, the keys waiting: read, their count (the target\'s queue, and an overflowed '
           'queue\'s 11th and 12th); written, the keys waiting become the storage\'s first n (KEYQ_SET), n 0-12, '
           'a count over 12 ILLEGAL QUANTITY when it runs (the VIC-20 would read its memory pointers)'),
}
REGISTERS['vickeys'] = {
    **{k: reg(f'KEYD+{k}', 'mapped', f'{631 + k}, a key waiting: within the count the target\'s queue\'s key; '
              'beyond it what the VIC-20 leaves there, one shift down per key taken (the bytes beyond the count '
              'not kept when keys are both typed and taken between two accesses: declared)') for k in range(10)},
    **{k: reg(f'MEMSTR{"+1" if k == 11 else ""}', 'declared',
              f'{631 + k}, the start of memory\'s {"high" if k == 11 else "low"} byte on the VIC-20, here an '
              f'overflowed queue\'s {k + 1}th key only: it starts as an unexpanded VIC-20\'s '
              f'({16 if k == 11 else 0}) and takes the queue\'s shifts, the VIC-20\'s memory pointer not '
              'changed; GET and INPUT don\'t see the key (declared)') for k in (10, 11)},
}

# A home's character memory: one class for every byte (l1_contract.CHIPS 'bytes'), each byte the
# same, so not a register each (the design record, part 4)
BYTES = {
    'vicfont': reg('ROW', 'mapped', 'a glyph\'s row in the program\'s font (font 2): the byte\'s code its offset / '
                   '8 through SCREEN_TO_NATIVE, its row the offset\'s low three bits; written, GFX_GLYPHROW; read, '
                   'GFX_GETGLYPHROW of font 2'),
    'vicchar': reg('ROW', 'mapped', 'a glyph\'s row in the machine\'s own font: font 0 below $8800, font 1 above, '
                   'the code (offset mod 2048) / 8 through SCREEN_TO_NATIVE; read, GFX_GETGLYPHROW, the target\'s own '
                   'glyph for the same character (decision A); written, nothing, as for ROM'),
}


def fixed_for(entry, home):
    """A register's fixed bits (mask, value) on a home, or None."""
    f = entry.get('fixed')
    if isinstance(f, dict):
        return f.get(home)
    return f
