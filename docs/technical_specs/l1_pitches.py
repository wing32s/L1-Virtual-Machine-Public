"""The registered pitch units (the design record).

A source's sound keeps its own parameters, as the source wrote them, keyed by
its chip (SND_TED: the TED's), as a character keeps its code page. Beside its
pitch it carries L1's portable pitch, PITCH4: hertz x 4 (0-65535, a quarter
hertz to 16383.75 Hz). The source's own machine plays the source's value as it
is; every other machine plays PITCH4, the nearest it can with its real clock.
A constant's PITCH4 the compiler works out from the unit's formula; a computed
one comes from the unit's conversion native, which the link deletes on the
unit's own machine (there the value is played as it is).

A source unit's value is read at its machine's NTSC clock: L1's standard for
timings and pitches (October 29, 2026), whichever standard the program runs on.
"""

UNITS = {
    # the SID's frequency number (the C64): Hz = v * clock / 2^24
    'sid': dict(clock=1022727, to_hz=lambda v: v * 1022727 / 2 ** 24, to_hz_native='SND_SID_HZ'),
    # the TED's tone register (the Plus/4), 0-1023: Hz = clock / 16 / (1023 - v)
    'ted': dict(clock=1789773, to_hz=lambda v: 1789773 / 16 / (1023 - v) if v < 1023 else None, to_hz_native='SND_TED_HZ'),
    # POKEY's divider (the Atari): reserved until the Atari has sound
    'pokey': dict(clock=1789790, to_hz=None),
}

# each machine's own unit: the one its chip takes (None: no sound)
MACHINE_PITCH = {'c64': 'sid', 'plus4': 'ted', 'atari': None, 'bench': None}


# the SID's filter cutoff (0-2047), as the machines without a SID approximate it:
# about 30 + 5.8 x the number, in hertz (SND_FILTER_DROP's thresholds)
SID_CUTOFF_HZ = lambda r: 30 + 5.8 * r


def pitch4(unit, value):
    """A value in the unit as PITCH4 (hertz x 4, rounded; 65535 past its top),
    as the unit's conversion native gives it."""
    if unit == 'sid':
        return min(65535, (value * 15980 + 32768) >> 16)                 # 15980 = 1022727 * 4 / 2^24 * 65536
    if unit == 'ted':
        d = 1023 - value
        return 65535 if d <= 0 else min(65535, (447443 + d // 2) // d)     # 447443 = 1789773 / 16 * 4
    hz = UNITS[unit]['to_hz'](value)
    return 65535 if hz is None else min(65535, round(hz * 4))


def own_natives(machine):
    """The conversion natives the link deletes on the machine: its own unit's."""
    unit = MACHINE_PITCH.get(machine)
    native = UNITS[unit].get('to_hz_native') if unit else None
    return (native,) if native else ()
