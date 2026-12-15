# SPDX-License-Identifier: Apache-2.0
"""This repository's acceptance: the three independence tests (Python 3.9 or later, nothing else).

    python tests/run_independence.py

1. **Front-end independence:** a producer written from these documents alone (examples/hello_frontend.py)
   writes an object; the producer kit (conformance/producer/l1check.py) finds it valid; the reference
   interpreter runs it and prints what it should. Every fixture's object is valid by l1check too.
2. **Target independence:** the consumer kit's runner (conformance/run_fixtures.py) drives an
   implementation through its command interface only (examples/reference_target.py: the reference
   interpreter as a new target would be run), and every fixture it claims passes; the encoding tables
   pass their check (conformance/encodings/check_table.py).
3. **Release independence:** run from a clean checkout, this script uses nothing outside the repository
   and nothing beyond Python's standard library (it fails if any import resolves outside it).

Exit status 0 when all pass."""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PY = sys.executable
FAILED = []


def check(name, ok, detail=''):
    print(f"{'pass' if ok else 'FAIL'}  {name}" + (f'\n      {detail}' if detail and not ok else ''))
    if not ok:
        FAILED.append(name)


def run(*args, **kw):
    return subprocess.run([PY, *args], cwd=ROOT, capture_output=True, text=True, encoding='latin-1', **kw)


def front_end():
    with tempfile.TemporaryDirectory() as t:
        obj = os.path.join(t, 'hello.l1')
        r = run('examples/hello_frontend.py', obj)
        check('the example producer writes an object', r.returncode == 0 and os.path.exists(obj), r.stderr)
        r = run('conformance/producer/l1check.py', obj)
        check('l1check finds it valid', r.returncode == 0, r.stdout + r.stderr)
        r = run('conformance/reference/l1ref.py', obj)
        check('the reference interpreter runs it: HELLO', r.stdout.replace('\r', '\n').strip() == 'HELLO',
              repr(r.stdout) + r.stderr)
    fixtures = sorted(os.path.join('conformance', 'baseline2', n) for n in os.listdir(os.path.join(ROOT, 'conformance', 'baseline2'))
                      if n.endswith('.l1'))
    r = run('conformance/producer/l1check.py', *fixtures)
    check(f'l1check finds every fixture valid ({len(fixtures)})', r.returncode == 0, (r.stdout + r.stderr)[-2000:])


def target():
    with tempfile.TemporaryDirectory() as t:
        sys.path.insert(0, os.path.join(ROOT, 'conformance', 'reference'))
        import l1ref
        claims = os.path.join(t, 'implements.json')
        json.dump(sorted(l1ref.IMPLEMENTS | set(l1ref.NATIVES)), open(claims, 'w'))
        target_cmd = f'"{PY}" examples/reference_target.py {{object}}'
        r = run('conformance/run_fixtures.py', '--run', target_cmd, '--implements', claims)
        check('every claimed fixture passes through the command interface', r.returncode == 0, r.stdout[-2000:] + r.stderr)
    r = run('conformance/run_fixtures.py')
    check('every claimed fixture passes on the reference interpreter', r.returncode == 0, r.stdout[-2000:] + r.stderr)
    r = run('conformance/encodings/check_table.py', os.path.join('spec', 'encodings'))
    check('the encoding registry passes its check', r.returncode == 0, (r.stdout + r.stderr)[-2000:])


def release():
    outside = sorted({m.__file__ for m in list(sys.modules.values())
                      if getattr(m, '__file__', None) and not os.path.abspath(m.__file__).startswith(ROOT)
                      and not os.path.abspath(m.__file__).startswith((sys.base_prefix, sys.prefix))})
    check('nothing imported from outside the repository or the standard library', not outside, ', '.join(outside))


def main():
    front_end()
    target()
    release()
    print(f'{"all passed" if not FAILED else str(len(FAILED)) + " failed"}')
    sys.exit(1 if FAILED else 0)


if __name__ == '__main__':
    main()
