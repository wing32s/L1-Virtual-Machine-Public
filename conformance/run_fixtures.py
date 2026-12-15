# SPDX-License-Identifier: Apache-2.0
"""Run the conformance fixtures (conformance/baseline2) on an L1 implementation and compare each with
the text it must print.

    python conformance/run_fixtures.py                          the reference interpreter
    python conformance/run_fixtures.py --run "CMD {object}" [--implements FILE] [--machine NAME]
                                                                 an implementation of your own
    python conformance/run_fixtures.py --list                   the fixtures that would run

**Which fixtures run.** An implementation claims the instructions and natives it implements (by their
contract names: spec/data/contract.json); a fixture runs where everything it covers is claimed
(fixtures.json's `covers`) and it is claimed for every machine, or declared `portable`, or reads the
editor's screen (`editor`) -- those whose text is the same wherever the service exists. --implements FILE
names the claims, a JSON list; without it, the reference interpreter's own.

**Your implementation's interface** (--run): the command, with {object} replaced by a fixture's `.l1`
path, run from a fresh start for each fixture. Its standard input and output are **bytes**, never
text: it reads the fixture's typed lines on its standard input (INPUT's), each line's bytes as typed --
edit keys and other control codes among them -- ended by a line feed (10); and its keys from the
environment variable L1_KEYS (GET's, in order, each character's code its byte). It writes what the
program printed on the console to its standard output, as the console captures it, a byte a character:
RETURN a new line, CLR `<CLR>`, cursor right a space, other controls nothing, a typed line's echo as
typed. With L1_SCREEN=1 it writes the final screen's rows instead, a row a line. Its exit status isn't
read. --machine NAME compares with NAME.MACHINE.txt where a fixture has one (a machine printing an
error number, a report or a color its own way: conformance/README.md), else NAME.txt.

**A pass** is the output equal to the expected text, trailing newlines aside; a screen fixture, its rows
equal with letters as capitals, trailing spaces, blank rows and BASIC's READY. dropped. The runner exits
1 if any fixture fails."""
import argparse
import json
import os
import shlex
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(HERE, 'baseline2')
REFERENCE = os.path.join(HERE, 'reference')
BUDGET = 20_000_000


def reference_claims():
    sys.path.insert(0, REFERENCE)
    import l1ref
    return l1ref.IMPLEMENTS | set(l1ref.NATIVES)


def claimed(manifest, can):
    return sorted(n for n, v in manifest.items()
                  if (set(v['machines']) - {'bench'} == {'c64', 'plus4', 'atari'} or v.get('portable')
                      or v.get('editor')) and set(v['covers']) <= can)


def console_text(console, echoes=()):
    """The console as the fixtures capture it (above)."""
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


def screen_rows(text):
    rows = [row.rstrip().upper() for row in text.split('\n')]
    while rows and rows[-1] in ('', 'READY.'):
        rows.pop()
    return rows


def expected_for(name, machine):
    own = os.path.join(FIXTURES, f'{name}.{machine}.txt')
    return open(own if os.path.exists(own) else os.path.join(FIXTURES, name + '.txt'), encoding='latin-1').read()


def run_reference(path, typed, keys, screen):
    sys.path.insert(0, REFERENCE)
    import l1ref
    m = l1ref.Machine(l1ref.load(open(path, 'rb').read()), lines=typed, keys=keys)
    m.run(BUDGET)
    return m.dev.screen.text() if screen else console_text(m.dev.console, m.dev.echoes)


def run_command(command, path, typed, keys, screen):
    env = dict(os.environ, L1_KEYS=keys, L1_SCREEN='1' if screen else '')
    data = b''.join(line.encode('latin-1') + b'\n' for line in typed)
    # (on Windows a quoted word keeps its quotes from shlex: dropped, so a quoted path with spaces works)
    words = shlex.split(command, posix=os.name != 'nt')
    words = [w[1:-1] if len(w) > 1 and w[0] == w[-1] == '"' else w for w in words]
    args = [w.replace('{object}', path) for w in words]
    r = subprocess.run(args, input=data, capture_output=True, env=env, timeout=600)
    return r.stdout.decode('latin-1')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--run', help='your implementation: a command with {object}')
    ap.add_argument('--implements', help='a JSON list of the instructions and natives it implements')
    ap.add_argument('--machine', default='reference', help='its expected texts: NAME.MACHINE.txt where there is one')
    ap.add_argument('--list', action='store_true')
    args = ap.parse_args()
    manifest = json.load(open(os.path.join(FIXTURES, 'fixtures.json')))
    can = set(json.load(open(args.implements))) if args.implements else reference_claims()
    names = claimed(manifest, can)
    if args.list:
        print('\n'.join(names))
        return
    failed = []
    for name in names:
        v = manifest[name]
        typed, keys, screen = v.get('typed', []), v.get('keys', ''), v.get('screen')
        path = os.path.join(FIXTURES, name + '.l1')
        got = (run_command(args.run, path, typed, keys, screen is not None) if args.run
               else run_reference(path, typed, keys, screen is not None))
        if screen is not None:
            ok = screen_rows(got) == screen_rows('\n'.join(screen))
        else:
            ok = got.rstrip('\n') == expected_for(name, args.machine).rstrip('\n')
        print(f"{'pass' if ok else 'FAIL'}  {name}")
        if not ok:
            failed.append(name)
    print(f'{len(names) - len(failed)} of {len(names)} passed')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
