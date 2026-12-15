# SPDX-License-Identifier: Apache-2.0
"""check_table: LSR 2's compatibility kit for the encoding registry (docs/technical_specs/text_code.md,
section 4; the design record).

    python conformance/encodings/check_table.py [spec/encodings]        check the whole registry
    python conformance/encodings/check_table.py TABLE.json ...           check tables (with the registry's private page)

It enumerates every defined character of each encoding and checks that the registry gives it a
valid Unicode identity: no fallback logic, no special case for any encoding. It reads only the
registry's own files, with the standard library: a table someone submits is checked the same way.
Each failure names the rule it breaks, as [TXT-4-1]. Exit status 1 if any table fails.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REGISTRY = os.path.normpath(os.path.join(HERE, '..', '..', 'spec', 'encodings'))
PRIVATE_FIRST, PRIVATE_LAST = 0xF0000, 0xFFFFD
GENUINE_MACHINE_CONTROLS = {0x00, 0x07, 0x09, 0x0D}       # (TXT-4-4: Unicode's own, where a machine's is one)
KINDS = {'glyph', 'control', 'key'}

CHECKS = {
    'TXT-4-1': 'every defined character has a Unicode identity: the table is complete',
    'TXT-4-2': 'one entry per byte sequence, one identity each: a Unicode scalar value, never a surrogate',
    'TXT-4-3': 'a private identity is published, with its meaning, in l1-private.json',
    'TXT-4-4': "a machine's control is one of Unicode's own only where it is genuinely one",
    'TXT-4-6': 'a character-set switch names a registered encoding',
    'TXT-4-8': "a machine's policy declares the identity conversion for its own encodings",
    'TXT-4-9': "every character of a machine's own encoding is native there, in its own state",
    'TXT-4-10': "a target policy covers every identity the registry has, in each of the machine's states",
    'TXT-4-11': "the table follows the registry's format",
}


def cp_of(text):
    """'U+0041' -> 0x41, or None."""
    if not isinstance(text, str) or not text.startswith('U+'):
        return None
    try:
        return int(text[2:], 16)
    except ValueError:
        return None


class Report:
    def __init__(self):
        self.found = []
        self.bad = set()                      # ((table, bytes)) of entries that broke a rule

    def fail(self, ident, where, what):
        assert ident in CHECKS, ident
        self.found.append((ident, where, what))


def check_private(data, r):
    """{code point: name} from l1-private.json, its form checked."""
    out = {}
    if not isinstance(data, dict) or not isinstance(data.get('identities'), list):
        r.fail('TXT-4-11', 'l1-private.json', 'no identities list')
        return out
    for i, e in enumerate(data['identities']):
        cp = cp_of(e.get('unicode'))
        if cp is None or not PRIVATE_FIRST <= cp <= PRIVATE_LAST:
            r.fail('TXT-4-3', f'l1-private.json #{i}', f'{e}: not a plane-15 code point')
            continue
        if not e.get('name') or not e.get('meaning'):
            r.fail('TXT-4-3', f'l1-private.json #{i}', f'{e["unicode"]}: published without its name and meaning')
        if cp in out:
            r.fail('TXT-4-3', f'l1-private.json #{i}', f'{e["unicode"]} given twice')
        out[cp] = e['name']
    return out


def check_table(data, private, encodings, r, where='table'):
    """The table's identities ({code point}); failures into r."""
    ids = set()
    if not isinstance(data, dict) or not isinstance(data.get('characters'), list) or not data.get('name'):
        r.fail('TXT-4-11', where, 'not a table: a name and a characters list')
        return ids
    family = data.get('family')
    seen, leads = set(), set()
    for i, e in enumerate(data['characters']):
        at = f'{where} #{i}'
        b = e.get('bytes')
        try:
            raw = bytes.fromhex(b)
        except (TypeError, ValueError):
            r.fail('TXT-4-11', at, f'bytes {b!r}')
            continue
        if raw in seen:
            r.fail('TXT-4-2', at, f'bytes {b} have a second entry')
        seen.add(raw)
        if e.get('undefined') or e.get('source'):
            continue
        if e.get('lead'):
            leads.add(raw[0])
            continue
        cp = cp_of(e.get('unicode'))
        if cp is None:
            r.fail('TXT-4-1', at, f'bytes {b}: no Unicode identity')
            continue
        if not 0 <= cp <= 0x10FFFF or 0xD800 <= cp <= 0xDFFF:
            r.fail('TXT-4-2', at, f'{e["unicode"]} is no Unicode scalar value')
            r.bad.add((data['name'], b))
            continue
        if e.get('kind') not in KINDS:
            r.fail('TXT-4-11', at, f'kind {e.get("kind")!r}')
        if PRIVATE_FIRST <= cp <= PRIVATE_LAST and cp not in private:
            r.fail('TXT-4-3', at, f'{e["unicode"]} is not in l1-private.json')
            continue
        if (family in ('commodore', 'atari') and e.get('kind') == 'control' and cp < PRIVATE_FIRST
                and cp not in GENUINE_MACHINE_CONTROLS):
            r.fail('TXT-4-4', at, f'{e["unicode"]} for a machine control')
            r.bad.add((data['name'], b))
            continue
        if 'switches_to' in e and e['switches_to'] not in encodings:
            r.fail('TXT-4-6', at, f'switches to {e["switches_to"]!r}, no registered encoding')
        ids.add(cp)
    singles = {raw[0] for raw in seen if len(raw) == 1}
    missing = [x for x in range(256) if x not in singles]
    if missing:
        r.fail('TXT-4-1', where, f'no entry for byte(s) {", ".join(f"{x:02X}" for x in missing[:8])}'
                                 f'{"..." if len(missing) > 8 else ""}')
    for raw in seen:
        if len(raw) == 2 and raw[0] not in leads:
            r.fail('TXT-4-2', where, f'{raw.hex().upper()}: a two-byte character whose lead byte isn\'t one')
    return ids


def check_target(data, ids, r, where):
    states = data.get('states') if isinstance(data, dict) else None
    if not isinstance(states, dict) or not isinstance(data.get('policy'), list):
        r.fail('TXT-4-11', where, 'not a target policy: states and a policy list')
        return
    covered = set()
    for i, e in enumerate(data['policy']):
        lo, hi = cp_of(e.get('unicode')), cp_of(e.get('through', e.get('unicode')))
        if lo is None or hi is None or hi < lo:
            r.fail('TXT-4-11', f'{where} #{i}', f'{e.get("unicode")} through {e.get("through")}')
            continue
        run = sorted(c for c in ids if lo <= c <= hi)
        if e.get('count', 1) != len(run):
            r.fail('TXT-4-10', f'{where} #{i}', f'{e["unicode"]}: count {e.get("count", 1)}, '
                                                 f'but {len(run)} registered identities there')
        if set(e.get('states', {})) != set(states):
            r.fail('TXT-4-10', f'{where} #{i}', f'{e["unicode"]}: states {sorted(e.get("states", {}))}')
        for s in e.get('states', {}).values():
            if len(s) != 1 + ('as' in s) or not set(s) <= {'native', 'approximate', 'omit', 'state', 'as'}:
                r.fail('TXT-4-11', f'{where} #{i}', f'{e["unicode"]}: {s}')
        covered.update(run)
    lost = sorted(ids - covered)
    if lost:
        r.fail('TXT-4-10', where, f'{len(lost)} identities with no policy, from U+{lost[0]:04X}')


def load_registry(path=REGISTRY):
    """(the private page, {name: table}, {file: target policy}) as read from `path`."""
    tables, targets = {}, {}
    for name in sorted(os.listdir(path)):
        if name.endswith('.json') and name != 'l1-private.json':
            tables[name[:-5]] = _load(os.path.join(path, name))
    tdir = os.path.join(path, 'targets')
    for name in sorted(os.listdir(tdir)) if os.path.isdir(tdir) else []:
        targets[name] = _load(os.path.join(tdir, name))
    return _load(os.path.join(path, 'l1-private.json')), tables, targets


def check_preservation(target, tables, r, where):
    """TXT-4-8 and 4-9: a machine's own encodings pass through it unchanged."""
    states = target.get('states', {}) if isinstance(target, dict) else {}
    if sorted(states.values()) != sorted(target.get('identity_conversion', [])):
        r.fail('TXT-4-8', where, f'identity conversion {target.get("identity_conversion")}, own encodings '
                                 f'{sorted(states.values())}')
    policy = {}
    for e in target.get('policy', []):
        lo, hi = cp_of(e.get('unicode')), cp_of(e.get('through', e.get('unicode')))
        if lo is not None and hi is not None:
            policy[(lo, hi)] = e.get('states', {})
    spans = sorted(policy)
    for state, name in states.items():
        table = tables.get(name)
        for e in (table or {}).get('characters', []):
            cp = cp_of(e.get('unicode'))
            if cp is None or (name, e.get('bytes')) in r.bad:
                continue                              # (an entry that broke its own rule)
            span = next((s for s in spans if s[0] <= cp <= s[1]), None)
            if span is None:
                continue                              # (no policy at all: TXT-4-10's)
            outcome = policy[span].get(state, {})
            if not set(outcome) <= {'native', 'approximate', 'omit', 'state', 'as'}:
                continue                              # (a malformed outcome: TXT-4-11's)
            if 'native' not in outcome:
                r.fail('TXT-4-9', where, f'{name} {e["bytes"]} ({e["unicode"]}) is not native in state {state}')


def check_data(private_page, tables, targets):
    """[(id, where, what)] for a registry given as data."""
    r = Report()
    private = check_private(private_page, r)
    ids = set()
    for name, data in tables.items():
        ids |= check_table(data, private, set(tables), r, f'{name}.json')
    for name, data in targets.items():
        check_target(data, ids, r, f'targets/{name}')
        check_preservation(data, tables, r, f'targets/{name}')
    return r.found


def check_registry(path=REGISTRY):
    """[(id, where, what)] for the whole registry at `path`."""
    return check_data(*load_registry(path))


def _load(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('paths', nargs='*')
    a = ap.parse_args()
    if not a.paths or (len(a.paths) == 1 and os.path.isdir(a.paths[0])):
        found = check_registry(a.paths[0] if a.paths else REGISTRY)
    else:
        r = Report()
        private = check_private(_load(os.path.join(REGISTRY, 'l1-private.json')), r)
        names = {n[:-5] for n in os.listdir(REGISTRY) if n.endswith('.json')}
        for p in a.paths:
            check_table(_load(p), private, names, r, os.path.basename(p))
        found = r.found
    for ident, where, what in found:
        print(f'[{ident}] {where}: {what}')
    print('every table passes' if not found else f'{len(found)} failures')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
