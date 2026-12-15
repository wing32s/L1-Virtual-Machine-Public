# SPDX-License-Identifier: Apache-2.0
"""NUM_PICTURE and NUM_PICTURE_E, the reference interpreter's: the L1 book, 8.9
(docs/L1_Book/08_services.md), each part after the rule it implements [L1-8.9-k].
Built from the book's text alone. No dialect is in it: a front end maps its own
format language onto pictures.
"""

DEFAULT = ' ,.$'        # the fill, separator, point and money sign [L1-8.9-1]


def characters(s):
    """The four characters: " ,.$" with the first n replaced by s's [L1-8.9-1]."""
    s = s[:4]
    return s + DEFAULT[len(s):]


def numeral(text):
    """D, P and N of a numeral [L1-8.9-3]."""
    body = text.strip()
    negative = body.startswith('-')
    mant, _, e = body.lstrip('-').partition('E')
    whole, _, frac = mant.partition('.')
    digits = (whole + frac).lstrip('0')
    if whole.strip('0'):
        p = len(whole.lstrip('0'))
    else:
        p = -(len(frac) - len(frac.lstrip('0')))
    p += int(e) if e else 0
    if not digits:
        digits, p, negative = '0', 0, False                     # zero: none before its point, never negative
    return digits, p, negative


def kept(seq, n):
    """The first n digits of seq (0s past its end), rounded: (digits, carried) [L1-8.9-3]."""
    digits = (seq + '0' * n)[:n]
    if n < len(seq) and seq[n] >= '5':
        if not digits or set(digits) == {'9'}:
            return '1' + '0' * n, True                           # all 9s (or none): 1 then 0s
        return str(int(digits) + 1).rjust(n, '0'), False
    return digits, False


def measure(picture):
    """B, A, whether it has a sign position, and its width [L1-8.9-2]."""
    before = after = 0
    side_after = False
    for c in picture:
        if c == '.':
            side_after = True
        elif c == '#':
            if side_after:
                after += 1
            else:
                before += 1
    sign = any(c in '+-' for c in picture)
    width = len(picture) + 3 * picture.count('E')
    return before, after, sign, width


def num_picture(text, picture, chars=DEFAULT):
    """The text NUM_PICTURE (no E in the picture) or NUM_PICTURE_E (one E) prints."""
    digits, p, negative = numeral(text)
    B, A, sign, width = measure(picture)
    m = 1 if negative and not sign else 0
    stars = '*' * width                                          # [L1-8.9-6]
    exponent = zeros = 0
    if 'E' not in picture:                                       # [L1-8.9-4]
        seq = '0' * (-p) + digits if p < 0 else digits
        v = max(p, 0)
        k, carried = kept(seq, v + A)
        if carried:
            v += 1
        blanks = B - v
        if blanks < 0 or (m and (blanks == 0 or (blanks == 1 and A == 0 and v == 0))):
            return stars
        if v == 0 and blanks - m > 0:
            blanks -= 1
            zeros = 1
    elif digits == '0':                                          # [L1-8.9-5]
        k, blanks = '0' * (B + A), 0
    else:
        r = B - m
        if r < 0 or (r == 0 and A == 0):
            return stars
        exponent = p - r
        k, carried = kept(digits, r + A)
        if carried:
            k = k[:r + A]
            exponent += 1
        if abs(exponent) > 99:
            return stars
        blanks = B - r
    return lay_out(picture, sign, negative, k, blanks, zeros, exponent, chars)


def lay_out(picture, sign, negative, digits, blanks, zeros, exponent, chars):
    """Each of the picture's characters, in order [L1-8.9-6]."""
    fill, separator, point, money = chars
    money_due = '$' in picture
    if money_due:
        zeros += 1
    out, printed, k, d = [], False, 0, 0
    while k < len(picture):
        c = picture[k]
        k += 1
        if c == ',':
            out.append(separator if printed else fill)
        elif c == '.':
            out.append(point)
        elif c == '+':
            out.append('-' if negative else '+')
        elif c == '-':
            out.append('-' if negative else fill)
        elif c == 'E':
            out.append('E' + ('-' if exponent < 0 else '+') + f'{abs(exponent):02d}')
        elif blanks:                                             # a digit position: # or $
            blanks -= 1
            if blanks == 0 and not sign:
                while k < len(picture) and picture[k] == ',':
                    out.append(fill)
                    k += 1
                out.append('-' if negative else fill)
            else:
                out.append(fill)
        elif zeros:
            zeros -= 1
            out.append(money if money_due else '0')
            money_due, printed = False, True
        else:
            out.append(digits[d] if d < len(digits) else '0')
            d += 1
            printed = True
    return ''.join(out)
