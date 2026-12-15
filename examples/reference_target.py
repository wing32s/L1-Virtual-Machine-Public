# SPDX-License-Identifier: Apache-2.0
"""The reference interpreter driven as a new target would be: conformance/run_fixtures.py's command
interface (its docstring), with nothing of the runner's own. The target independence test runs the
fixtures through it, as an implementation for a new processor would be run.

    python conformance/run_fixtures.py --run "python examples/reference_target.py {object}"
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'conformance', 'reference'))
import l1ref  # noqa: E402


def console_text(console, echoes):
    typed = {k for at, n in echoes for k in range(at, at + n)}
    out = []
    for k, b in enumerate(console):
        if k in typed:
            out.append(chr(b))
        elif b == 13:
            out.append('\n')
        elif b == 147:
            out.append('<CLR>')
        elif b == 29:
            out.append(' ')
        elif not (b < 32 or 128 <= b < 160):
            out.append(chr(b))
    return ''.join(out)


def main():
    # (bytes: each typed line's own, ended by a line feed -- never the console's text encoding)
    lines = sys.stdin.buffer.read().decode('latin-1').split('\n')[:-1]
    m = l1ref.Machine(l1ref.load(open(sys.argv[1], 'rb').read()), lines=lines, keys=os.environ.get('L1_KEYS', ''))
    m.run(20_000_000)
    text = m.dev.screen.text() if os.environ.get('L1_SCREEN') else console_text(m.dev.console, m.dev.echoes)
    sys.stdout.buffer.write(text.encode('latin-1', errors='replace'))


if __name__ == '__main__':
    main()
