"""Reject ambiguous routing across published Surge and Mihomo groups."""
import re
from itertools import combinations
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent
FILES = ('direct.txt', 'apple-intelligence.list', 'high-traffic.list', 'high-traffic-proxy.list', 'proxy.txt')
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
    if file in ('direct.txt', 'proxy.txt'):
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


def read_rules(root, name):
    return [parse(row.strip(), name, n)
            for n, row in enumerate((root / name).read_text().splitlines(), 1)
            if row.strip() and not row.lstrip().startswith('#')]


def parents(host):
    labels = host.split('.')
    return ['.'.join(labels[i:]) for i in range(len(labels))]


def index_rules(rules):
    exact, suffix, subtree, special = {}, {}, {}, []
    for rule in rules:
        if rule.kind not in ('DOMAIN', 'DOMAIN-SUFFIX'):
            special.append(rule)
            continue
        target = exact if rule.kind == 'DOMAIN' else suffix
        target.setdefault(rule.host, []).append(rule)
        for parent in parents(rule.host):
            subtree.setdefault(parent, []).append(rule)
    return exact, suffix, subtree, special


def conflicts(rule, index):
    exact, suffix, subtree, special = index
    if rule.kind == 'DOMAIN-SUFFIX':
        yield from subtree.get(rule.host, ())
    elif rule.kind == 'DOMAIN':
        yield from exact.get(rule.host, ())
    else:
        for group in (exact, suffix):
            for rules in group.values():
                yield from (r for r in rules if overlap(rule, r))
    if rule.kind in ('DOMAIN', 'DOMAIN-SUFFIX'):
        for parent in parents(rule.host)[int(rule.kind == 'DOMAIN-SUFFIX'):]:
            yield from suffix.get(parent, ())
    yield from (r for r in special if overlap(rule, r))


def china_services(root=ROOT):
    entries, exceptions = set(), set()
    for line in (root / 'china-services.txt').read_text().splitlines():
        parts = line.partition('#')[0].split()
        if not parts:
            continue
        row, *parents = parts
        parse(row, 'direct.txt', 0)
        if row in entries or '.' not in row.lstrip('.') or len(parents) > 1:
            raise ValueError(line)
        entries.add(row)
        if parents:
            parent = parents[0]
            parse(parent, 'proxy.txt', 0)
            if (row.startswith('.') or not parent.startswith('.') or
                    parent.count('.') < 2 or not row.endswith(parent)):
                raise ValueError(line)
            exceptions.add((row, parent[1:]))
    return entries, exceptions


def allowed(direct, proxy, exceptions):
    return (direct.kind == 'DOMAIN' and proxy.kind == 'DOMAIN-SUFFIX'
            and (direct.host, proxy.host) in exceptions)


def check(root=ROOT):
    groups = []
    for file in FILES:
        for name in (file, 'mihomo/' + Path(file).stem + '.list'):
            rules = read_rules(root, name)
            if not rules:
                raise ValueError('Empty list: ' + name)
            if name == file:
                surge = rules
                groups.append(surge)
            else:
                expected = [r[:2] for r in surge if ' URL-REGEX,' not in r.source]
                if [r[:2] for r in rules] != expected:
                    raise ValueError('Mihomo differs from Surge: ' + name)
    entries, exceptions = china_services(root)
    published = {r[:2] for r in groups[0]}
    for row in entries:
        if parse(row, 'direct.txt', 0)[:2] not in published:
            raise ValueError('Missing China service: ' + row)
    for _, parent in exceptions:
        if not any(r[:2] == ('DOMAIN-SUFFIX', parent) for r in groups[-1]):
            raise ValueError('Missing international suffix: ' + parent)
    errors = [f'{a.source} <-> {b.source}' for one, two in combinations(groups, 2)
              for index in [index_rules(one)] for b in two for a in conflicts(b, index)
              if not (one is groups[0] and two is groups[-1] and allowed(a, b, exceptions))]
    if errors:
        raise ValueError(f'{len(errors)} cross-group conflicts:\n' + '\n'.join(errors[:50]))
    print('All ten group pairs checked. No unexpected conflicts. Mihomo matches Surge.')


if __name__ == '__main__':
    check()
