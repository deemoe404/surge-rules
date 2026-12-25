"""Generate the lowest-priority domain set from V2Fly and local exclusions."""
import re
import sys
from pathlib import Path
from check_conflicts import allowed, china_services, ROOT, FILES, parse, read_rules, index_rules, conflicts


def collect(data):
    seen, entries = set(), set()

    def add(token):
        kind, _, host = token.rpartition(':')
        if kind in ('keyword', 'regexp') or token.startswith(('regexp:', 'keyword:')):
            return
        if kind not in ('', 'domain', 'full'):
            raise ValueError(token)
        host = host.encode('idna').decode().lower()
        if '.' not in host or host.endswith('.cn'):
            return
        if len(host) > 253 or not all(re.fullmatch('[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', x)
                                     for x in host.split('.')):
            raise ValueError(token)
        entries.add(('' if kind == 'full' else '.') + host)

    def visit(key, filters=frozenset()):
        if (key, filters) in seen:
            return
        if not re.fullmatch('[a-z0-9_!-]+', key) or (data / key).is_symlink():
            raise ValueError(key)
        seen.add((key, filters))
        for line in (data / key).read_text().splitlines():
            parts = line.partition('#')[0].lower().split()
            if not parts:
                continue
            token, *tags = parts
            if token.startswith('include:'):
                visit(token[8:], filters.union(tags))
            elif '@cn' not in tags and all(
                    ('@' + f[2:] not in tags) if f.startswith('@-') else f in tags
                    for f in filters):
                add(token)

    visit('geolocation-!cn')
    for line in (ROOT / 'overseas.txt').read_text().splitlines():
        for token in line.partition('#')[0].split():
            add(token)
    # Parent suffixes overlap dedicated download rules. Keep common hosts exact.
    entries.update(('google.com www.google.com accounts.google.com mail.google.com '
                    'drive.google.com docs.google.com github.com www.github.com api.github.com').split())
    return entries


def main(data):
    if data.is_symlink():
        raise ValueError(data)
    index = index_rules(r for file in FILES[:-1] for r in read_rules(ROOT, file))
    _, exceptions = china_services()
    entries = set()
    for row in collect(data):
        candidate = parse(row, 'proxy.txt', 0)
        if all(r.source.startswith('direct.txt:') and allowed(r, candidate, exceptions)
               for r in conflicts(candidate, index)):
            entries.add(row)
    def redundant(row):
        labels = row.lstrip('.').split('.')
        return any('.' + '.'.join(labels[i:]) in entries
                   for i in range(int(row.startswith('.')), len(labels)))
    rows = sorted(row for row in entries if not redundant(row))
    for required in ('google.com', 'www.google.com', '.tiktok.com', '.openai.com'):
        if required not in rows:
            raise ValueError('Missing ' + required)
    (ROOT / 'proxy.txt').write_text(''.join(row + '\n' for row in rows))
    print(len(rows), 'proxy entries')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
