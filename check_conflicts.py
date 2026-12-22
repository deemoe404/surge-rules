"""Reject ambiguous routing across published Surge and Mihomo groups."""
import re
from itertools import combinations
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent
FILES = ('direct.txt', 'apple-intelligence.list', 'high-traffic.list', 'high-traffic-proxy.list')
# Only high-traffic.list may contain these path rules. Check their host scopes.
CACHE = (r'^http://[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+(?::80)?/filestreamingservice/files/'
         r'[^?#]+\?(?:[^&#]*&)*cacheHostOrigin=tlu\.dl\.delivery\.mp\.microsoft\.com(?:&|$)')
PKI = {r'^http://www\.microsoft\.com/pki/', r'^http://www\.microsoft\.com/pkiops/'}


class Rule(NamedTuple):
    kind: str
    host: str
    source: str


def parse(row, file, number):
    source = f'{file}:{number} {row}'
    if file == 'direct.txt':
        kind = 'DOMAIN-SUFFIX' if row.startswith('.') else 'DOMAIN'
        host = row.removeprefix('.')
    else:
        kind, _, host = row.partition(',')
    if kind == 'URL-REGEX' and file == 'high-traffic.list':
        if host == CACHE:
            return Rule('IP', '', source)
        if host in PKI:
            return Rule('DOMAIN', 'www.microsoft.com', source)
    host = host.lower()
    if kind == 'DOMAIN-WILDCARD' and host.startswith('*.'):
        host = host[1:]
    elif kind == 'DOMAIN-WILDCARD' and host.startswith('*-'):
        host = host[1:]
    elif kind not in ('DOMAIN', 'DOMAIN-SUFFIX'):
        raise ValueError('Unsupported rule: ' + source)
    if not re.fullmatch(r'[a-z0-9-]+(?:\.[a-z0-9-]+)*', host.removeprefix('.')):
        raise ValueError('Invalid host: ' + source)
    return Rule(kind, host, source)


def overlap(a, b):
    if a.kind == 'IP' or b.kind == 'IP':
        other = b if a.kind == 'IP' else a
        return other.kind == 'IP' or bool(re.fullmatch(r'[0-9.]+', other.host))
    # Each supported pattern is an exact host or a literal tail with a free prefix.
    def tails(rule):
        if rule.kind == 'DOMAIN-SUFFIX':
            return [(rule.host, False), ('.' + rule.host, True)]
        return [(rule.host, rule.kind == 'DOMAIN-WILDCARD')]
    return any(x == y or (left and y.endswith(x)) or (right and x.endswith(y))
               for x, left in tails(a) for y, right in tails(b))


def check(root=ROOT):
    groups = []
    for file in FILES:
        for name in (file, 'mihomo/' + Path(file).stem + '.list'):
            rules = [parse(row.strip(), name, n)
                     for n, row in enumerate((root / name).read_text().splitlines(), 1)
                     if row.strip() and not row.lstrip().startswith('#')]
            if not rules:
                raise ValueError('Empty list: ' + name)
            if name == file:
                surge = rules
                groups.append(surge)
            else:
                expected = [r[:2] for r in surge if ' URL-REGEX,' not in r.source]
                if [r[:2] for r in rules] != expected:
                    raise ValueError('Mihomo differs from Surge: ' + name)
    errors = [f'{a.source} <-> {b.source}' for one, two in combinations(groups, 2)
              for a in one for b in two if overlap(a, b)]
    if errors:
        raise ValueError(f'{len(errors)} cross-group conflicts:\n' + '\n'.join(errors[:50]))
    print('All six group pairs clear. Mihomo matches Surge.')


if __name__ == '__main__':
    check()
