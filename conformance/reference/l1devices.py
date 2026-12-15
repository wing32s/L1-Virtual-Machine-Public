# SPDX-License-Identifier: Apache-2.0
"""The reference interpreter's devices (plan B step 6, decision 5): its screen,
keyboard, disk and printer, kept as files, written from the L1 book's
chapter 8 and the contract's records, never from a machine's runtime.

The reference is a machine of its own. Its facts:
- **its characters are the L1 text code** (text_code.md): 32-126 are ASCII,
  the controls and glyphs at PETSCII's values. So its screen shows a
  string's bytes as they are, and a text file holds them as they are.
- **its screen** is 40 columns by 25 rows, the text code's controls applied
  (RETURN, CLR, HOME, the cursor moves, RVS on and off, INST, DEL); it
  scrolls at the bottom of its window. PRINT's zones are 10 columns.
- **its cells** (book 8.7, GFX_SETCELL and GFX_GETCELL) hold the Commodores'
  screen codes, in its case set, and VGA colors. A printed character lands
  in its cell as a C64 shows it: the byte the spec's C64 policy prints it as
  (spec/encodings/targets/c64.json) in the case set the object was made for
  (its header's, as a link converts its text: a switch while it runs changes
  the glyphs, not the bytes), as that byte's screen code (`cbm_screen_code`),
  128 more in reverse video; a source's own byte as PETSCII's; a glyph the
  case set lacks (the policy omits it) as a space.
  Its color is the text color, starting as a C64's (light blue, as VGA's
  nearest), the background a C64's blue (the design record,
  decided November 27).
- **its keyboard** is a script: lines for INPUT and LINE INPUT, keys for
  GET. A typed line is echoed on the screen, then RETURN (as a machine's
  screen editor does). With no lines left, the run waits for input.
  Ahead of the script, the keyboard queue (KEYQ_SET, KEYQ_TAKE; the
  contract's KEYQ): ten keys a program put there, which GET takes first,
  and INPUT too, up to a RETURN, echoed as typed keys are (without a
  RETURN among them, the script's next line follows them on the line).
- **its disk** is a folder of files by name, with chapter 8.4's meanings:
  a missing file read is FILE NOT FOUND, a write replaces, an append and
  a random open create. LINE_OUT ends a line with RETURN and a line feed
  (13 10, a PC's text file); PRINT to a file writes RETURN (13), a
  Commodore's. Reading, a line ends at either, a line feed after a RETURN
  being part of it.
- **its printer** is a file of everything sent to it.
- **its handles:** 1 the keyboard, 2 the screen, 3 and up the rest, at most
  10 open (TOO MANY FILES).

The run's files (Devices.files): screen.txt (the final screen),
console.txt (everything printed on the screen), printer.txt, and each
disk file.
"""

import json
import os

import l1_charsets as CS
import l1_palettes as P

COLS, ROWS = 40, 25
KEYBOARD, SCREEN = 1, 2
MAX_OPEN = 10
KEYQ_CAPACITY = 10                 # the keyboard queue's: the Commodores' KERNALs' at start-up
EOF_STATUS = 64                    # READST after a read reached a file's end (a Commodore's bit; gap 4)
SPEC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'spec', 'encodings')
START_INK = P.nearest('vic2', 14, 'vga')           # (a C64's text color at power-on: measured, run64)
BACKGROUND = P.nearest('vic2', 6, 'vga')           # (... and its background)


def _cells():
    """({state: {text code byte: screen code}}, {state: {screen code: text code byte}},
    {color control: its VIC-II color}), from the spec's tables."""
    def load(*path):
        with open(os.path.join(SPEC, *path), encoding='utf-8') as f:
            return json.load(f)
    shown = {}
    for e in load('targets', 'c64.json')['policy']:
        first = int(e['unicode'][2:], 16)
        for u in range(first, first + e.get('count', 1)):
            shown[u] = e['states']
    code = {'upper': {}, 'lower': {}}
    back = {'upper': {}, 'lower': {}}
    inks = {}
    for c in load('l1-text-code.json')['characters']:
        b = int(c['bytes'], 16)
        if 'unicode' not in c:                     # a source's own byte: PETSCII's
            for state in code:
                code[state][b] = CS.cbm_screen_code(b)
            continue
        name = c.get('private', '')
        if name.startswith('TEXT COLOR VIC-II '):
            inks[b] = int(name.split()[3])
        if c['kind'] != 'glyph':
            continue
        for state, how in shown[int(c['unicode'][2:], 16)].items():
            native = how.get('native', how.get('approximate'))
            sc = CS.cbm_screen_code(int(native, 16)) if native else None
            code[state][b] = sc
            old = back[state].get(sc)               # (shown: the lowest byte showing it natively, else
            if sc is not None and (old is None or 'native' in how and not old[1]):   # approximately)
                back[state][sc] = (b, 'native' in how)
    return code, {s: {sc: b for sc, (b, _) in m.items()} for s, m in back.items()}, inks


CELL_CODE, CELL_TEXT, INKS = _cells()


class Waiting(Exception):
    """The program waits for a typed line the script doesn't have."""


def glyph(code):
    """A text-code byte as it shows: ASCII as itself, a graphics glyph as #,
    a control as nothing (None); a cell a code was written to with no text
    code of its own (-1) as #."""
    if code < 0:
        return '#'
    if 32 <= code <= 126:
        return chr(code)
    if code == 221:
        return '|'
    if code == 192 or 219 <= code <= 223:          # (the glyphs ASCII has at 96-127: ` { | } ~)
        return chr(code - 96)
    if 160 <= code <= 254:
        return '#'
    return None


def synthetic_glyph_row(font, code, row):
    """The book's synthetic font (8.7, A cell's glyph [L1-8.7-4]): this machine has no ROM, so its fonts 0
    and 1 are a fixed function of the font, the code and the row -- codes 0-127 (code + 16 x row + 64 x
    font) MOD 256, 128-255 the same row of the code less 128 inverted, as every Commodore's reversed half."""
    if code >= 128:
        return 255 - synthetic_glyph_row(font, code - 128, row)
    return (code + 16 * row + 64 * font) % 256


class Screen:
    """40 by 25 text-code cells, a cursor, reverse video, a text window; each
    cell's screen code and color too (the module's docstring)."""

    def __init__(self):
        self.cells = [[32] * COLS for _ in range(ROWS)]
        self.rvs_cells = [[False] * COLS for _ in range(ROWS)]
        self.codes = [[32] * COLS for _ in range(ROWS)]
        self.inks = [[START_INK] * COLS for _ in range(ROWS)]
        self.window(0, 0, COLS - 1, ROWS - 1)
        self.rvs = False
        self.lower = False             # (the case set: {SWLC} and {SWUC})
        self.linked_lower = False      # (the object's: its text's bytes, so its cells' codes)
        self.color = 0
        self.ink = START_INK
        # the cells' auxiliary values (the cell-state invariant: the design record,
        # step 2), opaque, moving with their codes; the policies a source library sets (GFX_EDITPOLICY)
        self.auxs = [[0] * COLS for _ in range(ROWS)]
        self.aux_clear, self.aux_ink = 0, 0
        self.aux_inks = {}             # (a color code -> the ink it sets; none: the ink kept)
        self.quote = False             # quote mode: a control printed as a character (a `"` toggles it)
        self.insert = 0                # INST's count: as many characters printed so
        self.editor = 'field'          # (the program's editor: Devices sets it; see line_rows)
        self.lsxp = None               # (an input's start while a home's editor edits it: see edit_line)
        # the fonts (book 8.7, GFX_FONTSELECT, GFX_GLYPHROW, GFX_GETGLYPHROW): 0 and 1 the book's
        # synthetic font, 2 the program's, starting as a copy of font 0; the font shown (no pixels
        # here: what a cell would show). A case switch printed while font 2 is shown is the
        # machine's own to say; this machine's leaves it, as the C64's does in its odd slot.
        self.font2 = [[synthetic_glyph_row(0, code, row) for row in range(8)] for code in range(256)]
        self.font = 0

    def select_font(self, font):
        self.font = font
        if font < 2:
            self.lower = font == 1

    def window(self, c1, r1, c2, r2):
        self.c1, self.r1, self.c2, self.r2 = c1, r1, c2, r2
        self.col, self.row = c1, r1
        self.cont = [False] * ROWS     # a row continuing the logical line above it (the KERNAL's link
                                       # table, $D9: its bit 7 clear), kept only where line_rows > 1

    def line_rows(self):
        """The rows a logical line may link, as the Commodore KERNALs' editors link them
        (the design record, amended): the C64's two rows of 40
        (cbm40, on the whole screen; the C64's ROM read, $E6B6-$E6F7, LNMX at most $4F), the VIC-20's
        four of 22 (cbm22, in a window 22 columns wide; its ROM's $E6F5, LNMX at most $57). Anywhere
        else (an input field, another window) every row is a line of its own."""
        if self.editor == 'cbm40' and (self.c1, self.r1, self.c2, self.r2) == (0, 0, COLS - 1, ROWS - 1):
            return 2
        if self.editor == 'cbm22' and self.c2 - self.c1 + 1 == 22:
            return 4
        return 1

    def line_start(self, row):
        """The first row of the logical line holding `row` (the KERNAL's FINDST: $E6ED, the VIC-20's $E719)."""
        while row > self.r1 and self.cont[row]:
            row -= 1
        return row

    def clear(self):
        for r in range(self.r1, self.r2 + 1):
            for c in range(self.c1, self.c2 + 1):
                self.cells[r][c], self.rvs_cells[r][c] = 32, False
                self.codes[r][c], self.inks[r][c] = 32, self.ink
                self.auxs[r][c] = self.aux_clear
            self.cont[r] = False
        self.col, self.row = self.c1, self.r1

    def _layers(self, cleared=True):
        """Every layer and the blank it takes: a cleared cell's auxiliary value is the clear value, an
        inserted or deleted-into one the ink's (the VIC-20's and the C64's KERNAL: measured, step 1)."""
        return ((self.cells, 32), (self.rvs_cells, False), (self.codes, 32), (self.inks, self.ink),
                (self.auxs, self.aux_clear if cleared else self.aux_ink))

    def policy(self, what, value):
        """GFX_EDITPOLICY (checked by the caller). The clear value also starts every cell's auxiliary
        value, a cell showing a character taking the ink (the invariant's rule 7)."""
        if what == 0:
            self.aux_clear = value
            self.auxs = [[self.aux_ink if self.codes[r][c] != 32 else value for c in range(COLS)]
                         for r in range(ROWS)]
        elif what == 1:
            self.aux_ink = value
        elif what >= 16:
            ink_code = next(k for k, v in INKS.items() if v == what - 16)
            if value is None:
                self.aux_inks.pop(ink_code, None)
            else:
                self.aux_inks[ink_code] = value

    def scroll(self):
        """The window up a row; with lines linked, again while its top row continues a line (the
        KERNAL's $E8EA, each pass lowering the input's start row, LSXP, by one: $E8FA). The rows it
        moved."""
        moved = 0
        while True:
            for layer, blank in self._layers():
                for r in range(self.r1, self.r2):
                    layer[r][self.c1:self.c2 + 1] = layer[r + 1][self.c1:self.c2 + 1]
                layer[self.r2][self.c1:self.c2 + 1] = [blank] * (self.c2 - self.c1 + 1)
            self.cont[self.r1:self.r2] = self.cont[self.r1 + 1:self.r2 + 1]
            self.cont[self.r2] = False
            moved += 1
            if self.lsxp is not None:
                self.lsxp[0] = (self.lsxp[0] - 1) & 255            # (a byte: below 0 it's negative)
            if not self.cont[self.r1]:
                return moved

    def next_line(self):
        """The cursor to the first row of the next logical line, column 0, scrolling at the bottom: the
        KERNAL's $E87C (RETURN, cursor down and right past a line's end, a line at its longest
        printed past), which halves LSXP first (LSR $C9)."""
        if self.lsxp is not None:
            self.lsxp[0] >>= 1
        row = self.row + 1
        while True:
            if row > self.r2:
                moved = self.scroll()
                row -= moved
                self.row -= moved
            elif self.cont[row]:
                row += 1
            else:
                break
        self.row, self.col = row, self.c1

    def newline(self):
        if self.line_rows() > 1:
            self.next_line()
            return
        self.col = self.c1
        if self.row < self.r2:
            self.row += 1
        else:                          # scroll the window up a row
            self.scroll()

    def setcell(self, col, row, code, ink, aux=None):
        """GFX_SETCELL: None keeps that half; off the screen, nothing."""
        if not (0 <= col < COLS and 0 <= row < ROWS):
            return
        if code is not None:
            self.codes[row][col] = code
            self.cells[row][col] = CELL_TEXT['lower' if self.linked_lower else 'upper'].get(code & 127, -1)
            self.rvs_cells[row][col] = code >= 128
        if ink is not None:
            self.inks[row][col] = ink
        if aux is not None:
            self.auxs[row][col] = aux

    def getcell(self, col, row, what):
        """GFX_GETCELL: what 0 the code, 1 the color, 2 the auxiliary value; off the screen a space on
        the background, the clear value."""
        if not (0 <= col < COLS and 0 <= row < ROWS):
            return (32, BACKGROUND, self.aux_clear)[what]
        return (self.codes, self.inks, self.auxs)[what][row][col]

    def literal(self, code):
        """Whether a control prints as its reversed character: in quote mode (DEL still acting) or while
        INST's count lasts (INST still acting), as the Commodore editors print them ($E745, $E77E,
        $E7EA, $E829); RETURN always acts."""
        if not (code < 32 or 128 <= code < 160) or code in (13, 141):
            return False
        if code < 128:
            return self.insert > 0 or code != 20 and self.quote
        return self.quote or code != 148 and self.insert > 0

    def put(self, code):
        """A byte printed."""
        self._put(code)
        if self.insert:                                # (a print with INST's count left: quote mode off)
            self.quote = False

    def _put(self, code):
        if self.literal(code):
            self._char(code, (code | 0x80) if code < 128 else (code & 0x7F) | 0xC0)
        elif code in (13, 141):                        # RETURN, SHIFT-RETURN: reverse, quote and insert off
            self.rvs = self.quote = False
            self.insert = 0
            self.newline()
        elif code == 147:                              # CLR
            self.clear()
        elif code == 19:                               # HOME
            self.col, self.row = self.c1, self.r1
        elif code == 17:                               # DOWN
            if self.row < self.r2 and not (self.line_rows() > 1 and not self.cont[self.row + 1]):
                self.row += 1
            else:                                      # (lines linked: the next line, $E7C8)
                col = self.col
                self.newline()
                self.col = col
        elif code == 145:                              # UP
            self.row = max(self.r1, self.row - 1)
        elif code == 29:                               # RIGHT
            if self.line_rows() > 1 and self.col == self.c2 and not (
                    self.row < self.r2 and self.cont[self.row + 1]):
                self.next_line()                       # (past a line's end: the next line, never a
            else:                                      # link: $E792)
                self.advance()
        elif code == 157:                              # LEFT
            if self.col > self.c1:
                self.col -= 1
            elif self.row > self.r1:
                self.row, self.col = self.row - 1, self.c2
        elif code == 18:
            self.rvs = True
        elif code == 146:
            self.rvs = False
        # DEL and INST: where lines link (line_rows), on the cursor's logical line, its rows' cells one
        # run (the book 8.2: L1-8.2-1; measured, the design record, l8 and l9);
        # else every row a line of its own, so a row is a line at its longest, where the Commodore
        # KERNALs' own rules apply (the C64's $E74C and $E7F2, the VIC-20's $E778 and $E839, the same
        # code; the design record)
        elif code in (20, 148) and self.line_rows() > 1 and self._edit_logical(code):
            pass
        elif code == 20:                               # DEL: the character left of the cursor
            if self.col > self.c1:
                self.col -= 1
                for layer, blank in self._layers(cleared=False):
                    line = layer[self.row]
                    line[self.col:self.c2] = line[self.col + 1:self.c2 + 1]
                    line[self.c2] = blank
            elif self.row > self.r1:                   # at a line's start: the last cell of the row
                self.row, self.col = self.row - 1, self.c2     # above blanked, the cursor there
                for layer, blank in self._layers(cleared=False):
                    layer[self.row][self.c2] = blank
        elif code == 148:                              # INST: a space at the cursor; nothing when the
            if self.codes[self.row][self.c2] == 32 and self.col < self.c2:   # row's last cell isn't a
                for layer, blank in self._layers(cleared=False):            # space, or the cursor's on it
                    line = layer[self.row]
                    line[self.col + 1:self.c2 + 1] = line[self.col:self.c2]
                    line[self.col] = blank
                self.insert += 1
        elif code in (14, 142):
            self.lower = code == 14
            if self.font < 2:                          # (font 2 shown: left, the machine's own rule)
                self.font = 1 if self.lower else 0
        elif code in INKS:
            self.color = code                          # (the text colors: shown only in the cells)
            self.ink = P.nearest('vic2', INKS[code], 'vga')
            self.aux_ink = self.aux_inks.get(code, self.aux_ink)
        elif glyph(code) is not None:
            if code == 34:
                self.quote = not self.quote
            sc = CELL_CODE['lower' if self.linked_lower else 'upper'].get(code)
            self._char(code, (32 if sc is None else sc) | (128 if self.rvs else 0))

    def _edit_logical(self, code):
        """DEL (20) or INST (148) on the cursor's logical line, where lines link: its rows' cells are
        one run. DEL takes the cell left of the cursor, the rest of the line moving left across its
        links, the last cell blank (l9: at a continuation row's start, the row above's last cell
        goes); INST puts a space at the cursor, the rest moving right, when the line's last cell is
        a space and the cursor isn't on it (l8), INSRT counted. False where the row rules apply
        instead: DEL at the line's start. INST when the line's last cell isn't a space does nothing:
        at the line's longest that is the KERNAL's rule; below it the KERNAL opens a row ($E839,
        read from the ROM, not measured), not reproduced (declared)."""
        first = self.line_start(self.row)
        rows = 1
        while first + rows <= self.r2 and self.cont[first + rows]:
            rows += 1
        cells = [(r, c) for r in range(first, first + rows) for c in range(self.c1, self.c2 + 1)]
        at = cells.index((self.row, self.col))
        if code == 20:
            if at == 0:
                return False
            at -= 1
            for layer, blank in self._layers(cleared=False):
                values = [layer[r][c] for r, c in cells[at + 1:]] + [blank]
                for (r, c), v in zip(cells[at:], values):
                    layer[r][c] = v
            self.row, self.col = cells[at]
            return True
        last_r, last_c = cells[-1]
        if self.codes[last_r][last_c] == 32 and at < len(cells) - 1:
            for layer, blank in self._layers(cleared=False):
                values = [blank] + [layer[r][c] for r, c in cells[at:-1]]
                for (r, c), v in zip(cells[at:], values):
                    layer[r][c] = v
            self.insert += 1
        return True

    def _char(self, code, screen_code):
        """A character into the cursor's cell (a control printed as one keeps its byte, reversed)."""
        self.cells[self.row][self.col] = code
        self.rvs_cells[self.row][self.col] = screen_code >= 128
        self.codes[self.row][self.col] = screen_code
        self.inks[self.row][self.col] = self.ink
        self.auxs[self.row][self.col] = self.aux_ink
        if self.insert:
            self.insert -= 1
        self.advance()

    def edit_line(self, typed, editor, capacity=255):
        """A typed line edited as the program's editor does, then RETURN, and the line read back
        (the design record). An input field ('field'): the line is
        the field's own (edit_field). A home's editor (the Commodores' $E5CA-$E683): each key printed,
        then the row under the cursor read back, from where the input began if it's still that row, to
        its last character that isn't a space (the row's first never looked at). Where lines link
        (line_rows), the logical line is read as the KERNAL reads it (edit_logical)."""
        if editor == 'field':
            return self.edit_field(typed, capacity)
        if self.line_rows() > 1:
            return self.edit_logical(typed)
        start_row, start_col = self.row, self.col
        for b in typed:
            if b == 0x83:                              # (SHIFT-RUN/STOP's LOAD and RUN: not typed)
                continue
            self.put(b)
        row = self.row
        frm = start_col if row == start_row else self.c1
        end = self.c2
        while end > self.c1 and self.codes[row][end] == 32:
            end -= 1
        self.quote = False
        return bytes(32 if c < 0 else c for c in self.cells[row][frm:end + 1])

    def edit_logical(self, typed):
        """A home's editor where lines link, as the KERNAL reads RETURN's line (the C64's $E602-$E630,
        the VIC-20's $E61D): the input's start kept as LSXP (its row, lowered by each scroll, halved
        by each move to a next line, a byte) and LSTP (its column within its logical line), from
        $F15B. The line read is the cursor's logical line, up to its last character that isn't a
        space (its first never looked at), from LSTP if the input began on that line's row -- the
        C64 asks first whether it began on the cursor's own row ($E591), the VIC-20 only the line's
        first ($E719) -- else from the line's start; nothing if LSTP is past its end. DEL and INST
        still act within a row (declared, item 4.4)."""
        width = self.c2 - self.c1 + 1
        start = self.line_start(self.row)
        self.lsxp = [self.row, (self.row - start) * width + self.col - self.c1]
        try:
            for b in typed:
                if b == 0x83:                          # (SHIFT-RUN/STOP's LOAD and RUN: not typed)
                    continue
                self.put(b)
            lsxp, lstp = self.lsxp
        finally:
            self.lsxp = None
        self.quote = False
        first = self.line_start(self.row)
        rows = 1
        while first + rows <= self.r2 and self.cont[first + rows]:
            rows += 1
        cells = [c for r in range(first, first + rows) for c in self.cells[r][self.c1:self.c2 + 1]]
        codes = [c for r in range(first, first + rows) for c in self.codes[r][self.c1:self.c2 + 1]]
        y = len(codes) - 1                             # (LNMX)
        while codes[y] == 32:
            y -= 1
            if y == 0:
                break
        end = y + 1                                    # (INDX)
        frm = 0
        if lsxp < 128:
            x = self.row
            if self.editor == 'cbm22' or x != lsxp:
                x = first
            if x == lsxp:
                if lstp >= end:
                    return b''
                frm = lstp
        return bytes(32 if c < 0 else c for c in cells[frm:end])

    def edit_field(self, typed, capacity):
        """The input field (the amendment to step 4 item 4; core_text.s's FieldEdit): a buffer of the
        reader's capacity, the input's length, the editing position, and where its first character
        shows (self.field_start, its row moved up as the window scrolls). Character i shows i cells on,
        wrapping at the window's edges. A character over-types at the position or adds at the end
        (dropped when full); DEL takes out the one before it, INST opens a space at it inside the input
        (INST's count on); LEFT and RIGHT move it, never before the start or past the end, nor onto a
        cell scrolled out of the window; UP, DOWN, HOME, CLR, SHIFT-RETURN do nothing; other controls
        act. Quote mode and INST's count are the KERNAL's rules, kept by the field: in either a control
        is stored and printed as its reversed character. After INST or DEL the rest prints again (a
        blank after a DEL, reverse off). The line is the buffer, as typed (trailing spaces kept); text
        on the screen that wasn't typed is never read. The cursor ends at the input's end."""
        self.quote, self.insert = False, 0
        buf, pos, quote, ins = [], 0, False, 0
        self.field_start = [self.row, self.col]
        cur = [self.row, self.col]

        def right(c):
            return [c[0], c[1] + 1] if c[1] < self.c2 else [c[0] + 1, self.c1]

        def left(c):
            return [c[0], c[1] - 1] if c[1] > self.c1 else [c[0] - 1, self.c2]

        def out(b):                                    # a byte of the line, printed at the cursor
            nonlocal cur
            self.row, self.col = cur
            if b < 32 or 128 <= b < 160:
                self._char(b, (b | 0x80) if b < 128 else (b & 0x7F) | 0xC0)
            else:
                self._put(b)
            self.quote, self.insert = False, 0
            want = right(cur)
            if self.row < want[0]:                     # the window scrolled: the field's rows moved up
                self.field_start[0] -= want[0] - self.row
            cur = [self.row, want[1]]

        def literal(b):
            if not (b < 32 or 128 <= b < 160):
                return True
            if b == 141:
                return False
            if b < 128:
                return ins > 0 or b != 20 and quote
            return quote or b != 148 and ins > 0

        def back():
            nonlocal pos, cur
            if pos == 0 or cur == [self.r1, self.c1]:
                return False
            pos -= 1
            cur = left(cur)
            return True

        def redraw(blanks):
            nonlocal cur
            for b in buf[pos:]:
                out(b)
            rvs, self.rvs = self.rvs, False
            for _ in range(blanks):
                out(32)
            self.rvs = rvs
            for _ in range(len(buf) - pos + blanks):
                cur = left(cur)

        for b in typed:
            if ins:
                quote = False
            if b == 0x83:                              # (SHIFT-RUN/STOP's LOAD and RUN: not typed)
                continue
            if literal(b):
                if pos >= capacity:
                    continue
                if pos < len(buf):
                    buf[pos] = b
                else:
                    buf.append(b)
                pos += 1
                if b == 34:
                    quote = not quote
                if ins:
                    ins -= 1
                out(b)
            elif b == 20:
                if back():
                    del buf[pos]
                    redraw(1)
            elif b == 148:
                if len(buf) < capacity and pos < len(buf):
                    buf.insert(pos, 32)
                    ins += 1
                    redraw(0)
            elif b == 157:
                back()
            elif b == 29:
                if pos < len(buf):
                    pos += 1
                    cur = right(cur)
            elif b not in (17, 145, 19, 147, 141):
                self.row, self.col = cur
                self._put(b)                           # (a color, RVS, the case: it acts)
            self.row, self.col = cur
        while pos < len(buf):
            pos += 1
            cur = right(cur)
        self.row, self.col = cur
        self.quote, self.insert = False, 0
        return bytes(buf)

    def advance(self):
        """The cursor on past a character printed. At a row's end, with lines linked (the KERNAL's
        $E6B6): into the line's next row; or, the line shorter than its longest, the next row linked
        to it (over-typed: a running program's AUTODN is 0), scrolling at the bottom, the row after
        it a line's start; or the next line."""
        if self.col < self.c2:
            self.col += 1
            return
        rows = self.line_rows()
        if rows == 1:
            self.newline()
            return
        nxt = self.row + 1
        if nxt <= self.r2 and self.cont[nxt]:
            self.row, self.col = nxt, self.c1
        elif self.row - self.line_start(self.row) + 1 >= rows:
            self.next_line()
        else:
            if nxt > self.r2:
                moved = self.scroll()
                nxt -= moved
            self.cont[nxt] = True
            if nxt < self.r2:
                self.cont[nxt + 1] = False
            self.row, self.col = nxt, self.c1

    def text(self):
        """The screen as text: each row, trailing spaces dropped."""
        rows = [''.join(glyph(c) or ' ' for c in row).rstrip() for row in self.cells]
        while rows and not rows[-1]:
            rows.pop()
        return '\n'.join(rows) + '\n'


class Channel:
    def __init__(self, kind, mode=0, name=b'', size=0):
        self.kind, self.mode, self.name, self.size = kind, mode, name, size
        self.pos = 0                   # (reading: the next byte)
        self.column = 0
        self.eof = False


class Devices:
    def __init__(self, lines=(), keys='', files=None, editor='field'):
        self.screen = Screen()
        self.editor = editor           # INPUT's: the program's home's editor, or an input field
        self.screen.editor = editor    # (and how its screen links lines: Screen.line_rows)
        self.console = bytearray()     # everything printed on the screen
        self.echoes = []               # (offset, length): the console's typed lines, kept as typed
        self.lines = list(lines)
        self.keys = [ord(k) for k in keys]
        self.keyq = []                 # the keyboard queue: the keys a program put there, ahead of the script
        self.disk = {(k.encode('latin-1') if isinstance(k, str) else k).upper(): bytearray(v)
                     for k, v in (files or {}).items()}
        self.printer = bytearray()
        self.handles = {KEYBOARD: Channel(1), SCREEN: Channel(2)}
        self.out, self.inp = SCREEN, KEYBOARD
        self.status = 0

    # -- output -----------------------------------------------------------------------
    def write(self, code):
        ch = self.handles.get(self.out)
        if ch is None or ch.kind == 2:
            self.screen.put(code)
            self.console.append(code)
            return
        if ch.kind == 3:
            self.printer.append(code)
        elif ch.kind == 4 and ch.mode in (1, 2):
            self.disk[ch.name].append(code)
        ch.column = 0 if code == 13 else ch.column + 1

    def column(self):
        ch = self.handles.get(self.out)
        if ch is None or ch.kind == 2:
            return self.screen.col - self.screen.c1
        return ch.column

    # -- input --------------------------------------------------------------------------
    def key(self):
        """GETIN: the next key, or 0; from a file, its next byte."""
        ch = self.handles.get(self.inp)
        if ch is None or ch.kind == 1:
            if self.keyq:
                return self.keyq.pop(0)
            return self.keys.pop(0) if self.keys else 0
        data = self.disk.get(ch.name, b'')
        if ch.pos >= len(data):
            self.status = EOF_STATUS
            return 0
        b = data[ch.pos]
        ch.pos += 1
        self.status = EOF_STATUS if ch.pos >= len(data) else 0
        return b

    def typed_line(self, capacity=255):
        """A line from the keyboard script, typed into the screen's editor, then RETURN; the line read
        back by the program's editor (Screen.edit_line), an input field's at most `capacity` (the
        reader's: INPUT_STR's 88, LINE_IN's 255)."""
        queued = bytearray()            # (the queue's keys first, up to a RETURN)
        while self.keyq and self.keyq[0] != 13:
            key = self.keyq.pop(0)
            if key == 131 and self.editor != 'field':
                # SHIFT-RUN/STOP taken by a home's editor: the keys waiting become LOAD, RETURN, RUN,
                # RETURN, those after it lost (the book 8.3: L1-8.3-1; the VIC-20's $E605-$E611, the
                # keyboard plan's q5)
                self.keyq[:] = list(b'LOAD\rRUN\r')
                continue
            queued.append(key)
        if self.keyq:
            self.keyq.pop(0)
            typed = bytes(queued)
        else:
            if not self.lines:
                self.keyq[:0] = queued      # (still waiting, as they were)
                raise Waiting()
            typed = bytes(queued) + self.lines.pop(0).encode('latin-1')
        line = self.screen.edit_line(typed, self.editor, capacity)
        self.echoes.append((len(self.console), len(typed)))
        self.console += typed
        self.screen.put(13)
        self.console.append(13)
        return line

    def file_line(self, ch):
        """A disk file's next line, its line end (13, a 10 after it) dropped."""
        data = self.disk.get(ch.name, b'')
        start = ch.pos
        while ch.pos < len(data) and data[ch.pos] not in (13, 10):
            ch.pos += 1
        line = bytes(data[start:ch.pos])
        if ch.pos < len(data) and data[ch.pos] == 13:
            ch.pos += 1
        if ch.pos < len(data) and data[ch.pos] == 10:
            ch.pos += 1
        ch.eof = ch.pos >= len(data)
        self.status = EOF_STATUS if ch.eof else 0
        return line

    def line(self, handle=None, capacity=255):
        """INPUT and LINE INPUT's line, from the keyboard (at most `capacity` in an input field) or a
        file."""
        ch = self.handles.get(self.inp if handle is None else handle)
        if ch is None or ch.kind == 1:
            return self.typed_line(capacity)
        return self.file_line(ch)

    # -- handles ------------------------------------------------------------------------
    def open(self, kind, mode, name, size, error):
        if kind == 1:
            return KEYBOARD
        if kind == 2:
            return SCREEN
        if len(self.handles) - 2 >= MAX_OPEN:
            error('TOO_MANY_FILES')
        if kind == 3:
            ch = Channel(3, mode)
        elif kind == 4:
            name = bytes(name).upper()
            if mode == 0 and name not in self.disk:
                error('FILE_NOT_FOUND')
            if mode == 1 or name not in self.disk:
                self.disk[name] = bytearray()
            ch = Channel(4, mode, name, size)
        else:
            error('DEVICE_NOT_PRESENT')
        handle = next(h for h in range(3, 256) if h not in self.handles)
        self.handles[handle] = ch
        return handle

    def close(self, handle):
        if handle in self.handles and handle not in (KEYBOARD, SCREEN):
            del self.handles[handle]
            if self.out == handle:
                self.out = SCREEN
            if self.inp == handle:
                self.inp = KEYBOARD
        return 1

    def close_all(self):
        for h in [h for h in self.handles if h not in (KEYBOARD, SCREEN)]:
            self.close(h)

    # -- random files (chapter 8.4: records count from 1; gap 5) ------------------------
    def record(self, handle, n):
        ch = self.handles[handle]
        return ch, self.disk[ch.name], (n - 1) * ch.size

    # -- the run's files ----------------------------------------------------------------
    def files(self):
        out = {'screen.txt': self.screen.text().encode('latin-1'),
               'console.txt': bytes(self.console),
               'printer.txt': bytes(self.printer)}
        for name, data in self.disk.items():
            out['disk/' + name.decode('latin-1')] = bytes(data)
        return out
