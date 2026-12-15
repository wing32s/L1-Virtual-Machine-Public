# SPDX-License-Identifier: Apache-2.0
"""The registry checks' own test cases (the design record): the registry
as published, then copies of it each broken by one mutation, naming the rule it breaks.
check_table must find the registry whole, and each copy broken by exactly its rule."""
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_table as T  # noqa: E402


def _entry(tables, name, byte):
    return next(e for e in tables[name]['characters'] if e['bytes'] == byte)


def _drop(name, byte):
    def m(p, t, g):
        t[name]['characters'] = [e for e in t[name]['characters'] if e['bytes'] != byte]
    return m


def _set(name, byte, **kw):
    def m(p, t, g):
        e = _entry(t, name, byte)
        for k, v in kw.items():
            if v is None:
                e.pop(k, None)
            else:
                e[k] = v
    return m


def _drop_policy(p, t, g):
    g['c64.json']['policy'] = [e for e in g['c64.json']['policy'] if e['unicode'] != 'U+0041']


def _miscount(p, t, g):
    e = next(e for e in g['atari.json']['policy'] if 'count' in e)
    e['count'] += 1


def _unpublish(p, t, g):
    p['identities'][0].pop('meaning')


def _no_lead(p, t, g):
    _entry(t, 'cp932', '81').pop('lead')
    _entry(t, 'cp932', '81')['undefined'] = True


# (name, the rule it breaks, how)
MUTATIONS = [
    ('a byte with no entry', 'TXT-4-1', _drop('petscii', '41')),
    ('an entry with no identity', 'TXT-4-1', _set('atascii', '41', unicode=None)),
    ('two entries for one byte', 'TXT-4-2',
     lambda p, t, g: t['cp437']['characters'].append(dict(_entry(t, 'cp437', '41')))),
    ('a surrogate identity', 'TXT-4-2', _set('petscii', '41', unicode='U+D800')),
    ('a two-byte character with no lead byte', 'TXT-4-2', _no_lead),
    ('a private identity not published', 'TXT-4-3', _set('petscii', '93', unicode='U+F0FFF')),
    ('a published private identity with no meaning', 'TXT-4-3', _unpublish),
    ('form feed for a machine control', 'TXT-4-4', _set('petscii', '93', unicode='U+000C')),
    ('a switch to no registered encoding', 'TXT-4-6', _set('petscii', '0E', switches_to='petscii-nope')),
    ('no identity conversion declared', 'TXT-4-8', lambda p, t, g: g['c64.json'].update(identity_conversion=[])),
    ("an own character the machine omits", 'TXT-4-9',
     lambda p, t, g: next(e for e in g['c64.json']['policy'] if e['unicode'] == 'U+2660')['states'].update(
         upper={'omit': 'broken'})),
    ('an identity with no policy', 'TXT-4-10', _drop_policy),
    ('a run that miscounts', 'TXT-4-10', _miscount),
    ('a policy outcome the format lacks', 'TXT-4-11',
     lambda p, t, g: g['plus4.json']['policy'][0]['states']['upper'].update(maybe='00') or
     g['plus4.json']['policy'][0]['states']['upper'].pop('native')),
    ('an unknown kind', 'TXT-4-11', _set('petscii', '41', kind='letter')),
]


def cases(path=T.REGISTRY):
    """[(name, rule, failures)]: the registry as published (rule None), then each mutation."""
    base = T.load_registry(path)
    out = [('the registry', None, T.check_data(*base))]
    for name, rule, how in MUTATIONS:
        p, t, g = copy.deepcopy(base)
        how(p, t, g)
        out.append((name, rule, T.check_data(p, t, g)))
    return out
