"""The character sets' Unicode identities: every byte of each registered machine character set
and the one Unicode code point it stands for (the design record; LSR 2).

Written by the toolchain from Wikipedia's PETSCII and ATASCII articles (the glyphs)
and each machine's own screen editor (the controls). Edit there, not here.

PRIVATE: L1's Private Use Area identities, code point PRIVATE_BASE + their index. Append only.
CHARSETS[name]["table"][byte]: a code point (int) or a PRIVATE name (str).
CHARSETS[name]["switches"]: {byte: the character set the bytes after it are read in}.
FACES[name]: {byte: (code point, inverse)}: a control's glyph, shown after ESC.
"""

PRIVATE_BASE = 0xF0000

PRIVATE = [
    ('CURSOR UP', 'control', 'Move the cursor up a line.'),
    ('CURSOR DOWN', 'control', 'Move the cursor down a line.'),
    ('CURSOR LEFT', 'control', 'Move the cursor left.'),
    ('CURSOR RIGHT', 'control', 'Move the cursor right.'),
    ('HOME', 'control', 'Move the cursor to the top left of the screen.'),
    ('CLEAR SCREEN', 'control', 'Clear the screen and move the cursor to the top left.'),
    ('DELETE', 'control', 'Delete the character left of the cursor, the rest of the line moving left.'),
    ('INSERT', 'control', 'Insert a space at the cursor, the rest of the line moving right.'),
    ('REVERSE ON', 'control', 'Show the characters that follow in reverse video.'),
    ('REVERSE OFF', 'control', 'Show the characters that follow normally.'),
    ('NEW LINE', 'control', 'Start a new line without ending the logical line (Commodore SHIFT-RETURN).'),
    ('LOWER CASE SET', 'control', 'Select the lower/upper case character set: the bytes that follow are read in it.'),
    ('UPPER CASE SET', 'control', 'Select the upper case/graphics character set: the bytes that follow are read in it.'),
    ('LOCK CASE', 'control', 'Disable SHIFT + Commodore switching the character set.'),
    ('UNLOCK CASE', 'control', 'Enable SHIFT + Commodore switching the character set.'),
    ('FLASH ON', 'control', 'Flash the characters that follow (the TED).'),
    ('FLASH OFF', 'control', 'Stop flashing the characters that follow (the TED).'),
    ('DELETE CHARACTER', 'control', 'Delete the character at the cursor (the Atari).'),
    ('DELETE LINE', 'control', "Delete the cursor's line, those below moving up (the Atari)."),
    ('INSERT LINE', 'control', "Insert a blank line at the cursor's line (the Atari)."),
    ('CLEAR TAB STOP', 'control', "Clear the tab stop at the cursor's column (the Atari)."),
    ('SET TAB STOP', 'control', "Set a tab stop at the cursor's column (the Atari)."),
    ('KEY STOP', 'key', 'The RUN/STOP key, as GET reads it: printed, nothing.'),
    ('KEY RUN', 'key', 'SHIFT-RUN/STOP, as GET reads it: printed, nothing.'),
    ('KEY HELP', 'key', 'The HELP key (the TED), as GET reads it: printed, nothing.'),
    ('KEY F1', 'key', 'Function key 1, as GET reads it: printed, nothing.'),
    ('KEY F2', 'key', 'Function key 2, as GET reads it: printed, nothing.'),
    ('KEY F3', 'key', 'Function key 3, as GET reads it: printed, nothing.'),
    ('KEY F4', 'key', 'Function key 4, as GET reads it: printed, nothing.'),
    ('KEY F5', 'key', 'Function key 5, as GET reads it: printed, nothing.'),
    ('KEY F6', 'key', 'Function key 6, as GET reads it: printed, nothing.'),
    ('KEY F7', 'key', 'Function key 7, as GET reads it: printed, nothing.'),
    ('KEY F8', 'key', 'Function key 8, as GET reads it: printed, nothing.'),
    ('TEXT COLOR VIC-II 0 BLACK', 'control', "Set the text color to the VIC-II's color 0, black."),
    ('TEXT COLOR VIC-II 1 WHITE', 'control', "Set the text color to the VIC-II's color 1, white."),
    ('TEXT COLOR VIC-II 2 RED', 'control', "Set the text color to the VIC-II's color 2, red."),
    ('TEXT COLOR VIC-II 3 CYAN', 'control', "Set the text color to the VIC-II's color 3, cyan."),
    ('TEXT COLOR VIC-II 4 PURPLE', 'control', "Set the text color to the VIC-II's color 4, purple."),
    ('TEXT COLOR VIC-II 5 GREEN', 'control', "Set the text color to the VIC-II's color 5, green."),
    ('TEXT COLOR VIC-II 6 BLUE', 'control', "Set the text color to the VIC-II's color 6, blue."),
    ('TEXT COLOR VIC-II 7 YELLOW', 'control', "Set the text color to the VIC-II's color 7, yellow."),
    ('TEXT COLOR VIC-II 8 ORANGE', 'control', "Set the text color to the VIC-II's color 8, orange."),
    ('TEXT COLOR VIC-II 9 BROWN', 'control', "Set the text color to the VIC-II's color 9, brown."),
    ('TEXT COLOR VIC-II 10 LIGHT RED', 'control', "Set the text color to the VIC-II's color 10, light red."),
    ('TEXT COLOR VIC-II 11 DARK GRAY', 'control', "Set the text color to the VIC-II's color 11, dark gray."),
    ('TEXT COLOR VIC-II 12 MEDIUM GRAY', 'control', "Set the text color to the VIC-II's color 12, medium gray."),
    ('TEXT COLOR VIC-II 13 LIGHT GREEN', 'control', "Set the text color to the VIC-II's color 13, light green."),
    ('TEXT COLOR VIC-II 14 LIGHT BLUE', 'control', "Set the text color to the VIC-II's color 14, light blue."),
    ('TEXT COLOR VIC-II 15 LIGHT GRAY', 'control', "Set the text color to the VIC-II's color 15, light gray."),
    ('TEXT COLOR TED $71 WHITE', 'control', "Set the text color to the TED's $71, white."),
    ('TEXT COLOR TED $32 RED', 'control', "Set the text color to the TED's $32, red."),
    ('TEXT COLOR TED $35 GREEN', 'control', "Set the text color to the TED's $35, green."),
    ('TEXT COLOR TED $46 BLUE', 'control', "Set the text color to the TED's $46, blue."),
    ('TEXT COLOR TED $48 ORANGE', 'control', "Set the text color to the TED's $48, orange."),
    ('TEXT COLOR TED $00 BLACK', 'control', "Set the text color to the TED's $00, black."),
    ('TEXT COLOR TED $29 BROWN', 'control', "Set the text color to the TED's $29, brown."),
    ('TEXT COLOR TED $5A YELLOW-GREEN', 'control', "Set the text color to the TED's $5A, yellow-green."),
    ('TEXT COLOR TED $6B PINK', 'control', "Set the text color to the TED's $6B, pink."),
    ('TEXT COLOR TED $5C BLUE-GREEN', 'control', "Set the text color to the TED's $5C, blue-green."),
    ('TEXT COLOR TED $6D LIGHT BLUE', 'control', "Set the text color to the TED's $6D, light blue."),
    ('TEXT COLOR TED $2E DARK BLUE', 'control', "Set the text color to the TED's $2E, dark blue."),
    ('TEXT COLOR TED $5F LIGHT GREEN', 'control', "Set the text color to the TED's $5F, light green."),
    ('TEXT COLOR TED $44 PURPLE', 'control', "Set the text color to the TED's $44, purple."),
    ('TEXT COLOR TED $77 YELLOW', 'control', "Set the text color to the TED's $77, yellow."),
    ('TEXT COLOR TED $63 CYAN', 'control', "Set the text color to the TED's $63, cyan."),
    ('COMMODORE CONTROL $01', 'control', 'Commodore byte 1: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $02', 'control', 'Commodore byte 2: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $04', 'control', 'Commodore byte 4: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $06', 'control', 'Commodore byte 6: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $07', 'control', 'Commodore byte 7: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $0A', 'control', 'Commodore byte 10: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $0B', 'control', 'Commodore byte 11: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $0C', 'control', 'Commodore byte 12: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $0F', 'control', 'Commodore byte 15: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $10', 'control', 'Commodore byte 16: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $15', 'control', 'Commodore byte 21: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $16', 'control', 'Commodore byte 22: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $17', 'control', 'Commodore byte 23: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $18', 'control', 'Commodore byte 24: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $19', 'control', 'Commodore byte 25: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $1A', 'control', 'Commodore byte 26: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $1B', 'control', 'Commodore byte 27: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $80', 'control', 'Commodore byte 128: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $82', 'control', 'Commodore byte 130: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $84', 'control', 'Commodore byte 132: a control with no function on the machine, kept as itself.'),
    ('COMMODORE CONTROL $8F', 'control', 'Commodore byte 143: a control with no function on the machine, kept as itself.'),
    ('ATARI ESCAPE', 'control', "The Atari's ESC: the byte after it is shown as its glyph, not acted on."),
    ('TED ESCAPE', 'control', "The TED's ESC: the byte after it is a screen-editor command (ESC K, ESC @ ...)."),
    ('INVERSE U+2665', 'glyph', 'U+2665 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+251C', 'glyph', 'U+251C in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+2518', 'glyph', 'U+2518 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+2524', 'glyph', 'U+2524 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+2510', 'glyph', 'U+2510 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+2571', 'glyph', 'U+2571 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+2572', 'glyph', 'U+2572 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+2663', 'glyph', 'U+2663 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+250C', 'glyph', 'U+250C in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+2500', 'glyph', 'U+2500 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+253C', 'glyph', 'U+253C in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+252C', 'glyph', 'U+252C in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+2534', 'glyph', 'U+2534 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+2514', 'glyph', 'U+2514 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0021', 'glyph', 'U+0021 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0022', 'glyph', 'U+0022 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0023', 'glyph', 'U+0023 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0024', 'glyph', 'U+0024 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0025', 'glyph', 'U+0025 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0026', 'glyph', 'U+0026 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0027', 'glyph', 'U+0027 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0028', 'glyph', 'U+0028 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0029', 'glyph', 'U+0029 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+002A', 'glyph', 'U+002A in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+002B', 'glyph', 'U+002B in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+002C', 'glyph', 'U+002C in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+002D', 'glyph', 'U+002D in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+002E', 'glyph', 'U+002E in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+002F', 'glyph', 'U+002F in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0030', 'glyph', 'U+0030 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0031', 'glyph', 'U+0031 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0032', 'glyph', 'U+0032 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0033', 'glyph', 'U+0033 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0034', 'glyph', 'U+0034 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0035', 'glyph', 'U+0035 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0036', 'glyph', 'U+0036 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0037', 'glyph', 'U+0037 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0038', 'glyph', 'U+0038 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0039', 'glyph', 'U+0039 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+003A', 'glyph', 'U+003A in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+003B', 'glyph', 'U+003B in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+003C', 'glyph', 'U+003C in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+003D', 'glyph', 'U+003D in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+003E', 'glyph', 'U+003E in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0040', 'glyph', 'U+0040 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0041', 'glyph', 'U+0041 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0042', 'glyph', 'U+0042 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0043', 'glyph', 'U+0043 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0044', 'glyph', 'U+0044 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0045', 'glyph', 'U+0045 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0046', 'glyph', 'U+0046 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0047', 'glyph', 'U+0047 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0048', 'glyph', 'U+0048 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0049', 'glyph', 'U+0049 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+004A', 'glyph', 'U+004A in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+004B', 'glyph', 'U+004B in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+004C', 'glyph', 'U+004C in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+004D', 'glyph', 'U+004D in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+004E', 'glyph', 'U+004E in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+004F', 'glyph', 'U+004F in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0050', 'glyph', 'U+0050 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0051', 'glyph', 'U+0051 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0052', 'glyph', 'U+0052 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0053', 'glyph', 'U+0053 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0054', 'glyph', 'U+0054 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0055', 'glyph', 'U+0055 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0056', 'glyph', 'U+0056 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0057', 'glyph', 'U+0057 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0058', 'glyph', 'U+0058 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0059', 'glyph', 'U+0059 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+005A', 'glyph', 'U+005A in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+005B', 'glyph', 'U+005B in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+005C', 'glyph', 'U+005C in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+005D', 'glyph', 'U+005D in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+005E', 'glyph', 'U+005E in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+005F', 'glyph', 'U+005F in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+2666', 'glyph', 'U+2666 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0061', 'glyph', 'U+0061 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0062', 'glyph', 'U+0062 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0063', 'glyph', 'U+0063 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0064', 'glyph', 'U+0064 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0065', 'glyph', 'U+0065 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0066', 'glyph', 'U+0066 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0067', 'glyph', 'U+0067 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0068', 'glyph', 'U+0068 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0069', 'glyph', 'U+0069 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+006A', 'glyph', 'U+006A in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+006B', 'glyph', 'U+006B in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+006C', 'glyph', 'U+006C in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+006D', 'glyph', 'U+006D in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+006E', 'glyph', 'U+006E in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+006F', 'glyph', 'U+006F in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0070', 'glyph', 'U+0070 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0071', 'glyph', 'U+0071 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0072', 'glyph', 'U+0072 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0073', 'glyph', 'U+0073 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0074', 'glyph', 'U+0074 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0075', 'glyph', 'U+0075 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0076', 'glyph', 'U+0076 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0077', 'glyph', 'U+0077 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0078', 'glyph', 'U+0078 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+0079', 'glyph', 'U+0079 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+007A', 'glyph', 'U+007A in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+2660', 'glyph', 'U+2660 in inverse video (an ATASCII character with no code point of its own).'),
    ('INVERSE U+007C', 'glyph', 'U+007C in inverse video (an ATASCII character with no code point of its own).'),
]

CHARSETS = {
    'petscii': {
        "switches": {14: 'petscii-lower'},
        "table": [
            0x0000, 'COMMODORE CONTROL $01', 'COMMODORE CONTROL $02', 'KEY STOP', 'COMMODORE CONTROL $04', 'TEXT COLOR VIC-II 1 WHITE', 'COMMODORE CONTROL $06', 'COMMODORE CONTROL $07', 'LOCK CASE', 'UNLOCK CASE', 'COMMODORE CONTROL $0A', 'COMMODORE CONTROL $0B', 'COMMODORE CONTROL $0C', 0x000D, 'LOWER CASE SET', 'COMMODORE CONTROL $0F',
            'COMMODORE CONTROL $10', 'CURSOR DOWN', 'REVERSE ON', 'HOME', 'DELETE', 'COMMODORE CONTROL $15', 'COMMODORE CONTROL $16', 'COMMODORE CONTROL $17', 'COMMODORE CONTROL $18', 'COMMODORE CONTROL $19', 'COMMODORE CONTROL $1A', 'COMMODORE CONTROL $1B', 'TEXT COLOR VIC-II 2 RED', 'CURSOR RIGHT', 'TEXT COLOR VIC-II 5 GREEN', 'TEXT COLOR VIC-II 6 BLUE',
            0x0020, 0x0021, 0x0022, 0x0023, 0x0024, 0x0025, 0x0026, 0x0027, 0x0028, 0x0029, 0x002A, 0x002B, 0x002C, 0x002D, 0x002E, 0x002F,
            0x0030, 0x0031, 0x0032, 0x0033, 0x0034, 0x0035, 0x0036, 0x0037, 0x0038, 0x0039, 0x003A, 0x003B, 0x003C, 0x003D, 0x003E, 0x003F,
            0x0040, 0x0041, 0x0042, 0x0043, 0x0044, 0x0045, 0x0046, 0x0047, 0x0048, 0x0049, 0x004A, 0x004B, 0x004C, 0x004D, 0x004E, 0x004F,
            0x0050, 0x0051, 0x0052, 0x0053, 0x0054, 0x0055, 0x0056, 0x0057, 0x0058, 0x0059, 0x005A, 0x005B, 0x00A3, 0x005D, 0x2191, 0x2190,
            0x2500, 0x2660, 0x1FB72, 0x1FB78, 0x1FB77, 0x1FB76, 0x1FB7A, 0x1FB71, 0x1FB74, 0x256E, 0x2570, 0x256F, 0x1FB7C, 0x2572, 0x2571, 0x1FB7D,
            0x1FB7E, 0x2022, 0x1FB7B, 0x2665, 0x1FB70, 0x256D, 0x2573, 0x25CB, 0x2663, 0x1FB75, 0x2666, 0x253C, 0x1FB8C, 0x2502, 0x03C0, 0x25E5,
            'COMMODORE CONTROL $80', 'TEXT COLOR VIC-II 8 ORANGE', 'COMMODORE CONTROL $82', 'KEY RUN', 'COMMODORE CONTROL $84', 'KEY F1', 'KEY F3', 'KEY F5', 'KEY F7', 'KEY F2', 'KEY F4', 'KEY F6', 'KEY F8', 'NEW LINE', 'UPPER CASE SET', 'COMMODORE CONTROL $8F',
            'TEXT COLOR VIC-II 0 BLACK', 'CURSOR UP', 'REVERSE OFF', 'CLEAR SCREEN', 'INSERT', 'TEXT COLOR VIC-II 9 BROWN', 'TEXT COLOR VIC-II 10 LIGHT RED', 'TEXT COLOR VIC-II 11 DARK GRAY', 'TEXT COLOR VIC-II 12 MEDIUM GRAY', 'TEXT COLOR VIC-II 13 LIGHT GREEN', 'TEXT COLOR VIC-II 14 LIGHT BLUE', 'TEXT COLOR VIC-II 15 LIGHT GRAY', 'TEXT COLOR VIC-II 4 PURPLE', 'CURSOR LEFT', 'TEXT COLOR VIC-II 7 YELLOW', 'TEXT COLOR VIC-II 3 CYAN',
            0x00A0, 0x258C, 0x2584, 0x2594, 0x2581, 0x258F, 0x2592, 0x2595, 0x1FB8F, 0x25E4, 0x1FB87, 0x251C, 0x2597, 0x2514, 0x2510, 0x2582,
            0x250C, 0x2534, 0x252C, 0x2524, 0x258E, 0x258D, 0x1FB88, 0x1FB82, 0x1FB83, 0x2583, 0x1FB7F, 0x2596, 0x259D, 0x2518, 0x2598, 0x259A,
            0x2500, 0x2660, 0x1FB72, 0x1FB78, 0x1FB77, 0x1FB76, 0x1FB7A, 0x1FB71, 0x1FB74, 0x256E, 0x2570, 0x256F, 0x1FB7C, 0x2572, 0x2571, 0x1FB7D,
            0x1FB7E, 0x2022, 0x1FB7B, 0x2665, 0x1FB70, 0x256D, 0x2573, 0x25CB, 0x2663, 0x1FB75, 0x2666, 0x253C, 0x1FB8C, 0x2502, 0x03C0, 0x25E5,
            0x00A0, 0x258C, 0x2584, 0x2594, 0x2581, 0x258F, 0x2592, 0x2595, 0x1FB8F, 0x25E4, 0x1FB87, 0x251C, 0x2597, 0x2514, 0x2510, 0x2582,
            0x250C, 0x2534, 0x252C, 0x2524, 0x258E, 0x258D, 0x1FB88, 0x1FB82, 0x1FB83, 0x2583, 0x1FB7F, 0x2596, 0x259D, 0x2518, 0x2598, 0x03C0,
        ],
    },
    'petscii-lower': {
        "switches": {142: 'petscii'},
        "table": [
            0x0000, 'COMMODORE CONTROL $01', 'COMMODORE CONTROL $02', 'KEY STOP', 'COMMODORE CONTROL $04', 'TEXT COLOR VIC-II 1 WHITE', 'COMMODORE CONTROL $06', 'COMMODORE CONTROL $07', 'LOCK CASE', 'UNLOCK CASE', 'COMMODORE CONTROL $0A', 'COMMODORE CONTROL $0B', 'COMMODORE CONTROL $0C', 0x000D, 'LOWER CASE SET', 'COMMODORE CONTROL $0F',
            'COMMODORE CONTROL $10', 'CURSOR DOWN', 'REVERSE ON', 'HOME', 'DELETE', 'COMMODORE CONTROL $15', 'COMMODORE CONTROL $16', 'COMMODORE CONTROL $17', 'COMMODORE CONTROL $18', 'COMMODORE CONTROL $19', 'COMMODORE CONTROL $1A', 'COMMODORE CONTROL $1B', 'TEXT COLOR VIC-II 2 RED', 'CURSOR RIGHT', 'TEXT COLOR VIC-II 5 GREEN', 'TEXT COLOR VIC-II 6 BLUE',
            0x0020, 0x0021, 0x0022, 0x0023, 0x0024, 0x0025, 0x0026, 0x0027, 0x0028, 0x0029, 0x002A, 0x002B, 0x002C, 0x002D, 0x002E, 0x002F,
            0x0030, 0x0031, 0x0032, 0x0033, 0x0034, 0x0035, 0x0036, 0x0037, 0x0038, 0x0039, 0x003A, 0x003B, 0x003C, 0x003D, 0x003E, 0x003F,
            0x0040, 0x0061, 0x0062, 0x0063, 0x0064, 0x0065, 0x0066, 0x0067, 0x0068, 0x0069, 0x006A, 0x006B, 0x006C, 0x006D, 0x006E, 0x006F,
            0x0070, 0x0071, 0x0072, 0x0073, 0x0074, 0x0075, 0x0076, 0x0077, 0x0078, 0x0079, 0x007A, 0x005B, 0x00A3, 0x005D, 0x2191, 0x2190,
            0x2500, 0x0041, 0x0042, 0x0043, 0x0044, 0x0045, 0x0046, 0x0047, 0x0048, 0x0049, 0x004A, 0x004B, 0x004C, 0x004D, 0x004E, 0x004F,
            0x0050, 0x0051, 0x0052, 0x0053, 0x0054, 0x0055, 0x0056, 0x0057, 0x0058, 0x0059, 0x005A, 0x253C, 0x1FB8C, 0x2502, 0x1FB95, 0x1FB98,
            'COMMODORE CONTROL $80', 'TEXT COLOR VIC-II 8 ORANGE', 'COMMODORE CONTROL $82', 'KEY RUN', 'COMMODORE CONTROL $84', 'KEY F1', 'KEY F3', 'KEY F5', 'KEY F7', 'KEY F2', 'KEY F4', 'KEY F6', 'KEY F8', 'NEW LINE', 'UPPER CASE SET', 'COMMODORE CONTROL $8F',
            'TEXT COLOR VIC-II 0 BLACK', 'CURSOR UP', 'REVERSE OFF', 'CLEAR SCREEN', 'INSERT', 'TEXT COLOR VIC-II 9 BROWN', 'TEXT COLOR VIC-II 10 LIGHT RED', 'TEXT COLOR VIC-II 11 DARK GRAY', 'TEXT COLOR VIC-II 12 MEDIUM GRAY', 'TEXT COLOR VIC-II 13 LIGHT GREEN', 'TEXT COLOR VIC-II 14 LIGHT BLUE', 'TEXT COLOR VIC-II 15 LIGHT GRAY', 'TEXT COLOR VIC-II 4 PURPLE', 'CURSOR LEFT', 'TEXT COLOR VIC-II 7 YELLOW', 'TEXT COLOR VIC-II 3 CYAN',
            0x00A0, 0x258C, 0x2584, 0x2594, 0x2581, 0x258F, 0x2592, 0x2595, 0x1FB8F, 0x1FB99, 0x1FB87, 0x251C, 0x2597, 0x2514, 0x2510, 0x2582,
            0x250C, 0x2534, 0x252C, 0x2524, 0x258E, 0x258D, 0x1FB88, 0x1FB82, 0x1FB83, 0x2583, 0x2713, 0x2596, 0x259D, 0x2518, 0x2598, 0x259A,
            0x2500, 0x0041, 0x0042, 0x0043, 0x0044, 0x0045, 0x0046, 0x0047, 0x0048, 0x0049, 0x004A, 0x004B, 0x004C, 0x004D, 0x004E, 0x004F,
            0x0050, 0x0051, 0x0052, 0x0053, 0x0054, 0x0055, 0x0056, 0x0057, 0x0058, 0x0059, 0x005A, 0x253C, 0x1FB8C, 0x2502, 0x1FB95, 0x1FB98,
            0x00A0, 0x258C, 0x2584, 0x2594, 0x2581, 0x258F, 0x2592, 0x2595, 0x1FB8F, 0x1FB99, 0x1FB87, 0x251C, 0x2597, 0x2514, 0x2510, 0x2582,
            0x250C, 0x2534, 0x252C, 0x2524, 0x258E, 0x258D, 0x1FB88, 0x1FB82, 0x1FB83, 0x2583, 0x2713, 0x2596, 0x259D, 0x2518, 0x2598, 0x1FB95,
        ],
    },
    'petscii-ted': {
        "switches": {14: 'petscii-ted-lower'},
        "table": [
            0x0000, 'COMMODORE CONTROL $01', 'COMMODORE CONTROL $02', 'KEY STOP', 'COMMODORE CONTROL $04', 'TEXT COLOR TED $71 WHITE', 'COMMODORE CONTROL $06', 'COMMODORE CONTROL $07', 'LOCK CASE', 'UNLOCK CASE', 'COMMODORE CONTROL $0A', 'COMMODORE CONTROL $0B', 'COMMODORE CONTROL $0C', 0x000D, 'LOWER CASE SET', 'COMMODORE CONTROL $0F',
            'COMMODORE CONTROL $10', 'CURSOR DOWN', 'REVERSE ON', 'HOME', 'DELETE', 'COMMODORE CONTROL $15', 'COMMODORE CONTROL $16', 'COMMODORE CONTROL $17', 'COMMODORE CONTROL $18', 'COMMODORE CONTROL $19', 'COMMODORE CONTROL $1A', 'TED ESCAPE', 'TEXT COLOR TED $32 RED', 'CURSOR RIGHT', 'TEXT COLOR TED $35 GREEN', 'TEXT COLOR TED $46 BLUE',
            0x0020, 0x0021, 0x0022, 0x0023, 0x0024, 0x0025, 0x0026, 0x0027, 0x0028, 0x0029, 0x002A, 0x002B, 0x002C, 0x002D, 0x002E, 0x002F,
            0x0030, 0x0031, 0x0032, 0x0033, 0x0034, 0x0035, 0x0036, 0x0037, 0x0038, 0x0039, 0x003A, 0x003B, 0x003C, 0x003D, 0x003E, 0x003F,
            0x0040, 0x0041, 0x0042, 0x0043, 0x0044, 0x0045, 0x0046, 0x0047, 0x0048, 0x0049, 0x004A, 0x004B, 0x004C, 0x004D, 0x004E, 0x004F,
            0x0050, 0x0051, 0x0052, 0x0053, 0x0054, 0x0055, 0x0056, 0x0057, 0x0058, 0x0059, 0x005A, 0x005B, 0x00A3, 0x005D, 0x2191, 0x2190,
            0x2500, 0x2660, 0x1FB72, 0x1FB78, 0x1FB77, 0x1FB76, 0x1FB7A, 0x1FB71, 0x1FB74, 0x256E, 0x2570, 0x256F, 0x1FB7C, 0x2572, 0x2571, 0x1FB7D,
            0x1FB7E, 0x2022, 0x1FB7B, 0x2665, 0x1FB70, 0x256D, 0x2573, 0x25CB, 0x2663, 0x1FB75, 0x2666, 0x253C, 0x1FB8C, 0x2502, 0x03C0, 0x25E5,
            'COMMODORE CONTROL $80', 'TEXT COLOR TED $48 ORANGE', 'FLASH ON', 'KEY RUN', 'FLASH OFF', 'KEY F1', 'KEY F3', 'KEY F5', 'KEY F7', 'KEY F2', 'KEY F4', 'KEY F6', 'KEY HELP', 'NEW LINE', 'UPPER CASE SET', 'COMMODORE CONTROL $8F',
            'TEXT COLOR TED $00 BLACK', 'CURSOR UP', 'REVERSE OFF', 'CLEAR SCREEN', 'INSERT', 'TEXT COLOR TED $29 BROWN', 'TEXT COLOR TED $5A YELLOW-GREEN', 'TEXT COLOR TED $6B PINK', 'TEXT COLOR TED $5C BLUE-GREEN', 'TEXT COLOR TED $6D LIGHT BLUE', 'TEXT COLOR TED $2E DARK BLUE', 'TEXT COLOR TED $5F LIGHT GREEN', 'TEXT COLOR TED $44 PURPLE', 'CURSOR LEFT', 'TEXT COLOR TED $77 YELLOW', 'TEXT COLOR TED $63 CYAN',
            0x00A0, 0x258C, 0x2584, 0x2594, 0x2581, 0x258F, 0x2592, 0x2595, 0x1FB8F, 0x25E4, 0x1FB87, 0x251C, 0x2597, 0x2514, 0x2510, 0x2582,
            0x250C, 0x2534, 0x252C, 0x2524, 0x258E, 0x258D, 0x1FB88, 0x1FB82, 0x1FB83, 0x2583, 0x1FB7F, 0x2596, 0x259D, 0x2518, 0x2598, 0x259A,
            0x2500, 0x2660, 0x1FB72, 0x1FB78, 0x1FB77, 0x1FB76, 0x1FB7A, 0x1FB71, 0x1FB74, 0x256E, 0x2570, 0x256F, 0x1FB7C, 0x2572, 0x2571, 0x1FB7D,
            0x1FB7E, 0x2022, 0x1FB7B, 0x2665, 0x1FB70, 0x256D, 0x2573, 0x25CB, 0x2663, 0x1FB75, 0x2666, 0x253C, 0x1FB8C, 0x2502, 0x03C0, 0x25E5,
            0x00A0, 0x258C, 0x2584, 0x2594, 0x2581, 0x258F, 0x2592, 0x2595, 0x1FB8F, 0x25E4, 0x1FB87, 0x251C, 0x2597, 0x2514, 0x2510, 0x2582,
            0x250C, 0x2534, 0x252C, 0x2524, 0x258E, 0x258D, 0x1FB88, 0x1FB82, 0x1FB83, 0x2583, 0x1FB7F, 0x2596, 0x259D, 0x2518, 0x2598, 0x03C0,
        ],
    },
    'petscii-ted-lower': {
        "switches": {142: 'petscii-ted'},
        "table": [
            0x0000, 'COMMODORE CONTROL $01', 'COMMODORE CONTROL $02', 'KEY STOP', 'COMMODORE CONTROL $04', 'TEXT COLOR TED $71 WHITE', 'COMMODORE CONTROL $06', 'COMMODORE CONTROL $07', 'LOCK CASE', 'UNLOCK CASE', 'COMMODORE CONTROL $0A', 'COMMODORE CONTROL $0B', 'COMMODORE CONTROL $0C', 0x000D, 'LOWER CASE SET', 'COMMODORE CONTROL $0F',
            'COMMODORE CONTROL $10', 'CURSOR DOWN', 'REVERSE ON', 'HOME', 'DELETE', 'COMMODORE CONTROL $15', 'COMMODORE CONTROL $16', 'COMMODORE CONTROL $17', 'COMMODORE CONTROL $18', 'COMMODORE CONTROL $19', 'COMMODORE CONTROL $1A', 'TED ESCAPE', 'TEXT COLOR TED $32 RED', 'CURSOR RIGHT', 'TEXT COLOR TED $35 GREEN', 'TEXT COLOR TED $46 BLUE',
            0x0020, 0x0021, 0x0022, 0x0023, 0x0024, 0x0025, 0x0026, 0x0027, 0x0028, 0x0029, 0x002A, 0x002B, 0x002C, 0x002D, 0x002E, 0x002F,
            0x0030, 0x0031, 0x0032, 0x0033, 0x0034, 0x0035, 0x0036, 0x0037, 0x0038, 0x0039, 0x003A, 0x003B, 0x003C, 0x003D, 0x003E, 0x003F,
            0x0040, 0x0061, 0x0062, 0x0063, 0x0064, 0x0065, 0x0066, 0x0067, 0x0068, 0x0069, 0x006A, 0x006B, 0x006C, 0x006D, 0x006E, 0x006F,
            0x0070, 0x0071, 0x0072, 0x0073, 0x0074, 0x0075, 0x0076, 0x0077, 0x0078, 0x0079, 0x007A, 0x005B, 0x00A3, 0x005D, 0x2191, 0x2190,
            0x2500, 0x0041, 0x0042, 0x0043, 0x0044, 0x0045, 0x0046, 0x0047, 0x0048, 0x0049, 0x004A, 0x004B, 0x004C, 0x004D, 0x004E, 0x004F,
            0x0050, 0x0051, 0x0052, 0x0053, 0x0054, 0x0055, 0x0056, 0x0057, 0x0058, 0x0059, 0x005A, 0x253C, 0x1FB8C, 0x2502, 0x1FB95, 0x1FB98,
            'COMMODORE CONTROL $80', 'TEXT COLOR TED $48 ORANGE', 'FLASH ON', 'KEY RUN', 'FLASH OFF', 'KEY F1', 'KEY F3', 'KEY F5', 'KEY F7', 'KEY F2', 'KEY F4', 'KEY F6', 'KEY HELP', 'NEW LINE', 'UPPER CASE SET', 'COMMODORE CONTROL $8F',
            'TEXT COLOR TED $00 BLACK', 'CURSOR UP', 'REVERSE OFF', 'CLEAR SCREEN', 'INSERT', 'TEXT COLOR TED $29 BROWN', 'TEXT COLOR TED $5A YELLOW-GREEN', 'TEXT COLOR TED $6B PINK', 'TEXT COLOR TED $5C BLUE-GREEN', 'TEXT COLOR TED $6D LIGHT BLUE', 'TEXT COLOR TED $2E DARK BLUE', 'TEXT COLOR TED $5F LIGHT GREEN', 'TEXT COLOR TED $44 PURPLE', 'CURSOR LEFT', 'TEXT COLOR TED $77 YELLOW', 'TEXT COLOR TED $63 CYAN',
            0x00A0, 0x258C, 0x2584, 0x2594, 0x2581, 0x258F, 0x2592, 0x2595, 0x1FB8F, 0x1FB99, 0x1FB87, 0x251C, 0x2597, 0x2514, 0x2510, 0x2582,
            0x250C, 0x2534, 0x252C, 0x2524, 0x258E, 0x258D, 0x1FB88, 0x1FB82, 0x1FB83, 0x2583, 0x2713, 0x2596, 0x259D, 0x2518, 0x2598, 0x259A,
            0x2500, 0x0041, 0x0042, 0x0043, 0x0044, 0x0045, 0x0046, 0x0047, 0x0048, 0x0049, 0x004A, 0x004B, 0x004C, 0x004D, 0x004E, 0x004F,
            0x0050, 0x0051, 0x0052, 0x0053, 0x0054, 0x0055, 0x0056, 0x0057, 0x0058, 0x0059, 0x005A, 0x253C, 0x1FB8C, 0x2502, 0x1FB95, 0x1FB98,
            0x00A0, 0x258C, 0x2584, 0x2594, 0x2581, 0x258F, 0x2592, 0x2595, 0x1FB8F, 0x1FB99, 0x1FB87, 0x251C, 0x2597, 0x2514, 0x2510, 0x2582,
            0x250C, 0x2534, 0x252C, 0x2524, 0x258E, 0x258D, 0x1FB88, 0x1FB82, 0x1FB83, 0x2583, 0x2713, 0x2596, 0x259D, 0x2518, 0x2598, 0x1FB95,
        ],
    },
    'atascii': {
        "switches": {},
        "table": [
            0x2665, 0x251C, 0x1FB87, 0x2518, 0x2524, 0x2510, 0x2571, 0x2572, 0x25E2, 0x2597, 0x25E3, 0x259D, 0x2598, 0x1FB82, 0x2582, 0x2596,
            0x2663, 0x250C, 0x2500, 0x253C, 0x2022, 0x2584, 0x258E, 0x252C, 0x2534, 0x258C, 0x2514, 'ATARI ESCAPE', 'CURSOR UP', 'CURSOR DOWN', 'CURSOR LEFT', 'CURSOR RIGHT',
            0x0020, 0x0021, 0x0022, 0x0023, 0x0024, 0x0025, 0x0026, 0x0027, 0x0028, 0x0029, 0x002A, 0x002B, 0x002C, 0x002D, 0x002E, 0x002F,
            0x0030, 0x0031, 0x0032, 0x0033, 0x0034, 0x0035, 0x0036, 0x0037, 0x0038, 0x0039, 0x003A, 0x003B, 0x003C, 0x003D, 0x003E, 0x003F,
            0x0040, 0x0041, 0x0042, 0x0043, 0x0044, 0x0045, 0x0046, 0x0047, 0x0048, 0x0049, 0x004A, 0x004B, 0x004C, 0x004D, 0x004E, 0x004F,
            0x0050, 0x0051, 0x0052, 0x0053, 0x0054, 0x0055, 0x0056, 0x0057, 0x0058, 0x0059, 0x005A, 0x005B, 0x005C, 0x005D, 0x005E, 0x005F,
            0x2666, 0x0061, 0x0062, 0x0063, 0x0064, 0x0065, 0x0066, 0x0067, 0x0068, 0x0069, 0x006A, 0x006B, 0x006C, 0x006D, 0x006E, 0x006F,
            0x0070, 0x0071, 0x0072, 0x0073, 0x0074, 0x0075, 0x0076, 0x0077, 0x0078, 0x0079, 0x007A, 0x2660, 0x007C, 'CLEAR SCREEN', 'DELETE', 0x0009,
            'INVERSE U+2665', 'INVERSE U+251C', 0x258A, 'INVERSE U+2518', 'INVERSE U+2524', 'INVERSE U+2510', 'INVERSE U+2571', 'INVERSE U+2572', 0x25E4, 0x259B, 0x25E5, 0x2599, 0x259F, 0x2586, 0x1FB85, 0x259C,
            'INVERSE U+2663', 'INVERSE U+250C', 'INVERSE U+2500', 'INVERSE U+253C', 0x25D8, 0x2580, 0x1FB8A, 'INVERSE U+252C', 'INVERSE U+2534', 0x2590, 'INVERSE U+2514', 0x000D, 'DELETE LINE', 'INSERT LINE', 'CLEAR TAB STOP', 'SET TAB STOP',
            0x2588, 'INVERSE U+0021', 'INVERSE U+0022', 'INVERSE U+0023', 'INVERSE U+0024', 'INVERSE U+0025', 'INVERSE U+0026', 'INVERSE U+0027', 'INVERSE U+0028', 'INVERSE U+0029', 'INVERSE U+002A', 'INVERSE U+002B', 'INVERSE U+002C', 'INVERSE U+002D', 'INVERSE U+002E', 'INVERSE U+002F',
            'INVERSE U+0030', 'INVERSE U+0031', 'INVERSE U+0032', 'INVERSE U+0033', 'INVERSE U+0034', 'INVERSE U+0035', 'INVERSE U+0036', 'INVERSE U+0037', 'INVERSE U+0038', 'INVERSE U+0039', 'INVERSE U+003A', 'INVERSE U+003B', 'INVERSE U+003C', 'INVERSE U+003D', 'INVERSE U+003E', 0x1FBC4,
            'INVERSE U+0040', 'INVERSE U+0041', 'INVERSE U+0042', 'INVERSE U+0043', 'INVERSE U+0044', 'INVERSE U+0045', 'INVERSE U+0046', 'INVERSE U+0047', 'INVERSE U+0048', 'INVERSE U+0049', 'INVERSE U+004A', 'INVERSE U+004B', 'INVERSE U+004C', 'INVERSE U+004D', 'INVERSE U+004E', 'INVERSE U+004F',
            'INVERSE U+0050', 'INVERSE U+0051', 'INVERSE U+0052', 'INVERSE U+0053', 'INVERSE U+0054', 'INVERSE U+0055', 'INVERSE U+0056', 'INVERSE U+0057', 'INVERSE U+0058', 'INVERSE U+0059', 'INVERSE U+005A', 'INVERSE U+005B', 'INVERSE U+005C', 'INVERSE U+005D', 'INVERSE U+005E', 'INVERSE U+005F',
            'INVERSE U+2666', 'INVERSE U+0061', 'INVERSE U+0062', 'INVERSE U+0063', 'INVERSE U+0064', 'INVERSE U+0065', 'INVERSE U+0066', 'INVERSE U+0067', 'INVERSE U+0068', 'INVERSE U+0069', 'INVERSE U+006A', 'INVERSE U+006B', 'INVERSE U+006C', 'INVERSE U+006D', 'INVERSE U+006E', 'INVERSE U+006F',
            'INVERSE U+0070', 'INVERSE U+0071', 'INVERSE U+0072', 'INVERSE U+0073', 'INVERSE U+0074', 'INVERSE U+0075', 'INVERSE U+0076', 'INVERSE U+0077', 'INVERSE U+0078', 'INVERSE U+0079', 'INVERSE U+007A', 'INVERSE U+2660', 'INVERSE U+007C', 0x0007, 'DELETE CHARACTER', 'INSERT',
        ],
    },
}

# -- the Commodores' screen codes (the design record) ------------------
# What the KERNAL writes to screen memory for each printable PETSCII byte, measured on the VIC-20's,
# the C64's and the Plus/4's own ROMs (run64, November 26, 2026: every one of the 192 printable bytes
# printed at the screen's home and read back; the same on all three machines; reverse video adds
# 128). The rule below gives all 192 measured values, PETSCII 255 (pi) the one exception to the
# ranges; every screen code 0-127 is reached. A test measures it again on the runners.

def cbm_screen_code(petscii):
    """The screen code the Commodores' KERNAL writes for a printable PETSCII byte (None for a
    control byte, which writes nothing)."""
    b = petscii
    if 32 <= b < 64:
        return b
    if 64 <= b < 96:
        return b - 64
    if 96 <= b < 128:
        return b - 32
    if 160 <= b < 192:
        return b - 64
    if 192 <= b < 255:
        return b - 128
    if b == 255:
        return 94                        # (pi, as PETSCII 126 is: measured)
    return None


def _inverse_name(identity):
    return f'INVERSE U+{identity:04X}' if isinstance(identity, int) else f'INVERSE {identity}'


# A glyph's inverse that is a character of its own, as ATASCII's table declares them (its byte n and
# n + 128 both printable: the space's inverse the full block, the left half block's the right half,
# ...). A reversed screen code takes it, so the Commodores' reversed space and the Atari's inverse
# space are one identity; any other reversed glyph is an INVERSE private identity.
INVERSE_GLYPH = {g: r for g, r in ((CHARSETS['atascii']['table'][n], CHARSETS['atascii']['table'][n + 128])
                                   for n in range(128))
                 if isinstance(g, int) and isinstance(r, int) and g >= 0x20 and r >= 0x20}


def _reversed(normal):
    """The 128 reversed glyphs of a screen-code set's 128 normal ones: each one's inverse character
    where it has one that isn't already a normal glyph of the set, else its INVERSE identity."""
    return [INVERSE_GLYPH[g] if g in INVERSE_GLYPH and INVERSE_GLYPH[g] not in normal else _inverse_name(g)
            for g in normal]


def _cbm_screen_table(petscii_set):
    """A screen-code set's 256 identities: codes 0-127 the glyph the lowest PETSCII byte writing that
    code shows in petscii_set's case set; 128-255 the same glyphs in reverse video."""
    glyphs = {}
    for b in range(256):
        s = cbm_screen_code(b)
        if s is not None and s not in glyphs:
            glyphs[s] = CHARSETS[petscii_set]['table'][b]
    normal = [glyphs[s] for s in range(128)]
    return normal + _reversed(normal)


# -- the Atari's internal codes (the same step) ------------------------------------------------------
# What the OS's screen editor writes to screen memory for each ATASCII byte, measured on the runners'
# Atari (runatari, OS-B and the 800XL's OS, November 26, 2026: every byte printed after ESC at a
# known cell and read back): 0-31 become 64-95, 32-95 become 0-63, 96-127 stay, and inverse adds
# 128. ATASCII 155 (the end of line) can't be measured so: after ESC the editor still ends the line
# and writes nothing. Its code, 219, is the rule's (the ESC glyph's 91, inverse).

def atari_internal_code(atascii):
    """The internal (screen) code of an ATASCII byte's glyph."""
    v = atascii & 0x7F
    return (v + 64 if v < 32 else v - 32 if v < 96 else v) | (atascii & 0x80)


def _atari_internal_table():
    """The internal codes' 256 identities: codes 0-127 the glyph of the ATASCII byte showing it (an
    editing control's own face, FACES', where its identity is the control); 128-255 those inverse."""
    atascii = CHARSETS['atascii']['table']
    normal = [None] * 128
    for a in range(128):
        g = atascii[a]
        if not isinstance(g, int) or g < 0x20:
            g = FACES['atascii'][a][0]
        normal[atari_internal_code(a)] = g
    return normal + _reversed(normal)


def _add_inverse_identities(names):
    have = {p[0] for p in PRIVATE}
    for name in names:
        if name not in have:
            glyph = name[len('INVERSE '):]
            PRIVATE.append((name, 'glyph', f'{glyph} in inverse video (a Commodore screen code\'s '
                                                'reversed glyph, or an ATASCII character, with no code point of its own).'))
            have.add(name)


FACES = {'atascii': {27: (9243, False), 28: (8593, False), 29: (8595, False), 30: (8592, False), 31: (8594, False), 125: (129200, False), 126: (9664, False), 127: (9654, False), 155: (10, True), 156: (8593, True), 157: (8595, True), 158: (8592, True), 159: (8594, True), 253: (129200, True), 254: (9664, True), 255: (9654, True)}}


for _name, _table in (('cbm-screen', _cbm_screen_table('petscii')),
                      ('cbm-screen-lower', _cbm_screen_table('petscii-lower')),
                      ('atari-internal', _atari_internal_table())):
    _add_inverse_identities([g for g in _table[128:] if isinstance(g, str)])
    CHARSETS[_name] = {"switches": {}, "table": _table}


# -- a screen code from one machine's set to another's (a SCREEN_VALUE or SCREEN_CALL value mark) ---
# Each family's screen-code sets, upper/graphics then lower/upper (the Atari has one).
SCREEN_SETS = {'commodore': ('cbm-screen', 'cbm-screen-lower'), 'atari': ('atari-internal', 'atari-internal')}


def screen_target(source, family, lower=False):
    """The screen-code set of `family` a `source` set's codes become: the source's own set where the
    family has it (a Commodore's case set travels with its program), else the family's set for the
    case the object prints in."""
    sets = SCREEN_SETS[family]
    return source if source in sets else sets[1 if lower else 0]


def screen_table(source, target):
    """(forward, missing): the 256-byte table taking `source`'s screen codes to `target`'s, by glyph
    identity, and the source codes with no equal. Each of those takes a target byte no equal
    produces -- its own number if free, else the lowest free one in its half (normal, reversed),
    else the lowest free -- so the table is a permutation (both sets have 256 distinct glyphs) and
    a program reading a cell back still tells every code apart."""
    where = {g: b for b, g in enumerate(CHARSETS[target]['table'])}
    forward = [where.get(g) for g in CHARSETS[source]['table']]
    missing = [s for s in range(256) if forward[s] is None]
    free = sorted(set(range(256)) - set(forward))
    for s in missing:
        half = [b for b in free if b & 0x80 == s & 0x80]
        b = s if s in free else (half or free)[0]
        forward[s] = b
        free.remove(b)
    return bytes(forward), missing


def screen_reverse(forward):
    """The table back: a cell's target code as the source's (forward is a permutation)."""
    out = bytearray(256)
    for s, n in enumerate(forward):
        out[n] = s
    return bytes(out)


def private_code(name):
    """The code point of a PRIVATE identity, by its name."""
    return PRIVATE_BASE + _PRIVATE_INDEX[name]


_PRIVATE_INDEX = {p[0]: i for i, p in enumerate(PRIVATE)}
