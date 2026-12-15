"""The machines' color palettes (plan B step 5, the design record).

L1's portable color is an index into VGA's default 256-color palette. A
source's own colors stay in its machine's palette, tagged (the COLOR
family, type_spec.md); the link maps each to the running machine's
nearest color by RGB distance, or, on the same palette, leaves it alone.

Each palette is a list of 0xRRGGBB values, indexed as the machine's color
register reads them. Sources:
  vga    VGA's BIOS default palette (mode 13h): 16 CGA/EGA colors, a 16-step
         gray ramp, 216 hue/saturation/brightness steps (3 brightnesses x 3
         saturations x 24 hues), 8 black. Built by its rule below, from the
         6-bit DAC values; to be checked against a real VGA BIOS (86Box).
  vic2   the C64's VIC-II: VICE 3.10's pepto-pal.vpl (Pepto, PAL).
  vic    the VIC-20's VIC: VICE 3.10's mike-pal.vpl (Mike, PAL).
  ted    the Plus/4's TED: VICE 3.10's yape-pal.vpl, index = luminance * 16 + hue.
  gtia   the Atari's GTIA: Altirra 4.40's default NTSC palette, by its own
         generator (palettegenerator.cpp, gtia.cpp's GetDefaultNTSCPreset,
         gtiatables.cpp's XL luma ramp); index = hue * 16 + luminance.
Regenerate the VICE ones with the scratch tool's method: read the .vpl files.
"""
import math

# Each palette's kind: 'fixed' (its colors are set: the link maps to the
# nearest) or 'programmable' (n registers of m colors: the link allocates a
# register for each color a program uses -- a later port's work).
KINDS = {
    'vga': ('programmable', 256, 262144),
    'vic2': ('fixed', 16, 16),
    'vic': ('fixed', 16, 16),
    'ted': ('fixed', 128, 121),
    'gtia': ('fixed', 256, 128),
    'amiga': ('programmable', 32, 4096),       # (P4: described, no runtime yet)
}


def _vga():
    six = [(0, 0, 0), (0, 0, 42), (0, 42, 0), (0, 42, 42), (42, 0, 0), (42, 0, 42), (42, 21, 0), (42, 42, 42),
           (21, 21, 21), (21, 21, 63), (21, 63, 21), (21, 63, 63), (63, 21, 21), (63, 21, 63), (63, 63, 21),
           (63, 63, 63)]
    six += [(v, v, v) for v in (0, 5, 8, 11, 14, 17, 20, 24, 28, 32, 36, 40, 45, 50, 56, 63)]
    for steps in ((0, 16, 31, 47, 63), (31, 39, 47, 55, 63), (45, 49, 54, 58, 63),
                  (0, 7, 14, 21, 28), (14, 17, 21, 24, 28), (20, 22, 24, 26, 28),
                  (0, 4, 8, 12, 16), (8, 10, 12, 14, 16), (11, 12, 13, 15, 16)):
        lo, hi = steps[0], steps[4]
        up, down = steps[1:4], steps[3:0:-1]
        ramp = [(lo, lo, hi)] + [(v, lo, hi) for v in up] + [(hi, lo, hi)] + [(hi, lo, v) for v in down]
        ramp += [(hi, lo, lo)] + [(hi, v, lo) for v in up] + [(hi, hi, lo)] + [(v, hi, lo) for v in down]
        ramp += [(lo, hi, lo)] + [(lo, hi, v) for v in up] + [(lo, hi, hi)] + [(lo, v, hi) for v in down]
        assert len(ramp) == 24
        six += ramp
    six += [(0, 0, 0)] * 8
    assert len(six) == 256

    def eight(v):
        return (v << 2) | (v >> 4)
    return [eight(r) << 16 | eight(g) << 8 | eight(b) for r, g, b in six]


def _gtia():
    hue_start, hue_step = -57.0, 27.1          # GetDefaultNTSCPreset: mHueStart, mHueRange / 15
    brightness, contrast, saturation = -0.04, 1.04, 0.20
    ramp = [0.0, 0.0658340, 0.1435022, 0.2093362, 0.2750246, 0.3408586, 0.4185267, 0.4843608,
            0.5156392, 0.5814733, 0.6591414, 0.7249754, 0.7906638, 0.8564978, 0.9341660, 1.0]
    co_r, co_g, co_b = (0.956, 0.621), (-0.272, -0.647), (-1.107, 1.704)
    out, angle = [], math.radians(hue_start)
    for hue in range(16):
        i = q = 0.0
        if hue:
            i, q = saturation * math.cos(angle), saturation * math.sin(angle)
            angle += math.radians(hue_step)
        chroma = [i * c[0] + q * c[1] for c in (co_r, co_g, co_b)]
        for luma in range(16):
            y = contrast * ramp[luma] + brightness
            r, g, b = (min(255, max(0, round((y + c) * 255))) for c in chroma)
            out.append(r << 16 | g << 8 | b)
    return out


VGA = _vga()
GTIA = _gtia()
VIC2 = [
    0x000000, 0xFFFFFF, 0x68372B, 0x70A4B2, 0x6F3D86, 0x588D43, 0x352879, 0xB8C76F,
    0x6F4F25, 0x433900, 0x9A6759, 0x444444, 0x6C6C6C, 0x9AD284, 0x6C5EB5, 0x959595,
]
VIC = [
    0x000000, 0xFFFFFF, 0xB61F21, 0x4DF0FF, 0xB43FFF, 0x44E237, 0x1A34FF, 0xDCD71B,
    0xCA5400, 0xE9B072, 0xE79293, 0x9AF7FD, 0xE09FFF, 0x8FE493, 0x8290FF, 0xE5DE85,
]
TED = [
    0x000000, 0x272727, 0x600F10, 0x00403F, 0x560466, 0x004B00, 0x1A1A8C, 0x353400,
    0x531E00, 0x472800, 0x184300, 0x610834, 0x00471E, 0x04297A, 0x28138F, 0x084800,
    0x000000, 0x373737, 0x6F1E1F, 0x004F4E, 0x651375, 0x045A05, 0x2A2A9C, 0x444400,
    0x632E00, 0x563800, 0x285200, 0x701743, 0x00562E, 0x14388A, 0x38229E, 0x175800,
    0x000000, 0x434343, 0x7C2B2C, 0x0B5C5B, 0x722082, 0x116711, 0x3637A8, 0x515000,
    0x6F3A00, 0x634400, 0x345F00, 0x7D2450, 0x0A633A, 0x214596, 0x452FAB, 0x246500,
    0x000000, 0x555555, 0x8D3C3D, 0x1C6D6C, 0x833193, 0x227822, 0x4748B9, 0x626100,
    0x804B11, 0x745500, 0x457000, 0x8E3561, 0x1B744B, 0x3256A7, 0x5640BC, 0x357600,
    0x000000, 0x797979, 0xB26162, 0x409190, 0xA755B7, 0x469D47, 0x6C6CDE, 0x868614,
    0xA57035, 0x997A22, 0x6A9415, 0xB35986, 0x3F9870, 0x567BCC, 0x7A64E1, 0x599A22,
    0x000000, 0xA9A9A9, 0xE19091, 0x70C1C0, 0xD785E7, 0x76CC76, 0x9C9CFF, 0xB6B644,
    0xD5A065, 0xC8A952, 0x9AC445, 0xE289B5, 0x6FC8A0, 0x86AAFB, 0xAA94FF, 0x89CA52,
    0x000000, 0xC7C7C7, 0xFFAFB0, 0x8FE0DF, 0xF6A3FF, 0x94EB95, 0xBABAFF, 0xD4D462,
    0xF3BE83, 0xE7C870, 0xB8E263, 0xFFA7D4, 0x8DE7BE, 0xA4C9FF, 0xC8B3FF, 0xA8E870,
    0x000000, 0xFAFAFA, 0xFFE2E3, 0xC2FFFF, 0xFFD6FF, 0xC7FFC8, 0xEDEDFF, 0xFFFF95,
    0xFFF1B6, 0xFFFBA3, 0xEBFF96, 0xFFDAFF, 0xC0FFF1, 0xD7FCFF, 0xFBE6FF, 0xDBFFA3,
]
PALETTES = {'vga': VGA, 'vic2': VIC2, 'vic': VIC, 'ted': TED, 'gtia': GTIA}
# Each machine's own palette: the colors its registers hold.
MACHINE_PALETTE = {'c64': 'vic2', 'plus4': 'ted', 'atari': 'gtia', 'bench': 'vic2'}


def nearest(source, index, target):
    """`source` palette's color `index` as `target`'s nearest (the least
    "redmean" distance: squared RGB differences weighted by the pair's mean
    red, a cheap stand-in for how the eye weighs them; a tie: the lowest
    index). The same palette: index."""
    if source == target:
        return index
    pal = PALETTES[source]
    rgb = pal[index % len(pal)]
    r, g, b = rgb >> 16, (rgb >> 8) & 0xFF, rgb & 0xFF
    best, best_d = 0, None
    for k, c in enumerate(PALETTES[target]):
        cr, cg, cb = c >> 16, (c >> 8) & 0xFF, c & 0xFF
        mean = (r + cr) / 2
        d = (2 + mean / 256) * (r - cr) ** 2 + 4 * (g - cg) ** 2 + (2 + (255 - mean) / 256) * (b - cb) ** 2
        if best_d is None or d < best_d:
            best, best_d = k, d
    return best


def table(source, target):
    """The 256-byte lookup a computed color crossing palettes goes through."""
    return bytes(nearest(source, k, target) for k in range(256))
