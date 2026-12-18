# SPDX-License-Identifier: AGPL-3.0-only
"""Build the high-traffic RULE-SET and legacy DOMAIN-SET from local, pinned-path inputs."""
from pathlib import Path
import re
import sys

base = Path(__file__).resolve().parent
dlc, sources = map(Path, sys.argv[1:])
rules = set()


def lines(path):
    for raw in path.read_text().splitlines():
        value = raw.split('#')[0].strip()
        if value:
            yield value


def add(value):
    host = value.removeprefix('.')
    if len(host) > 253 or not re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}', host):
        raise ValueError(value)
    rules.add(value)


def hit(host, entries):
    parts = host.split('.')
    return host in entries or any('.' + '.'.join(parts[i:]) in entries for i in range(len(parts)))


for value in lines(base/'high-extra.txt'):
    add(value)
for name in ['game-download', 'microsoft_cdn']:
    file = sources/name
    if '# License: AGPL 3.0' not in file.read_text():
        raise ValueError('Check source license: '+name)
    entries = list(lines(file))
    if not 30 <= len(entries) <= 150:
        raise ValueError(name)
    for entry in entries:
        if name == 'game-download':
            add(entry)
        else:
            kind, value = entry.split(',', 1)
            if kind == 'URL-REGEX':
                continue  # Never broaden a path to an entire host.
            add({'DOMAIN': '', 'DOMAIN-SUFFIX': '.'}[kind] + value)

for entry in lines(dlc/'category-game-platforms-download'):
    kind, _, domain = entry.split()[0].rpartition(':')
    add({'full': '', 'domain': '.', '': '.'}[kind]+domain)

blocked = set(lines(base/'high-exclude.txt'))
cn = set(lines(base/'direct.txt'))
rules = {r for r in rules if not hit(r.lstrip('.'), {'.'+h for h in blocked} | {'.skk.moe'})}
for host in blocked:
    if hit(host, rules):
        raise ValueError('Broader rule covers '+host)
for host in 'apple.com microsoft.com live.com steampowered.com akamaihd.net amazonaws.com sharepoint.com com.cn'.split():
    if hit(host, rules):
        raise ValueError('Unsafe parent '+host)
# Existing CN subscription wins. A CN exact match cannot cover a suffix.
def redundant(rule):
    host = rule.lstrip('.')
    parents = ['.' + host[i+1:] for i,c in enumerate(host) if c == '.']
    return (any(p in rules or p in cn for p in parents) or '.'+host in cn
            or (not rule.startswith('.') and (rule in cn or '.'+host in rules)))


rules = {r for r in rules if not redundant(r)}
for host in ('swcdn.apple.com apps.apple.com www.icloud.com public.dm.files.1drv.com '
             'download.windowsupdate.com officecdn.microsoft.com cdn.steamcontent.com '
             'download.epicgames.com download.xbox.com drivers.amd.com dl.appstreaming.autodesk.com').split():
    if not hit(host, rules):
        raise ValueError('Missing '+host)
out = base/'high-traffic.txt'
if not 120 <= len(rules) <= 500 or (out.exists() and abs(len(rules)-len(list(lines(out)))) > len(list(lines(out)))*.2):
    raise ValueError('Review unexpected size change: '+str(len(rules)))
out.write_text('# Modified Surge DOMAIN-SET | AGPL-3.0-only | SukkaW/Surge, V2Fly (MIT) and local additions\n'
               '# Source: https://github.com/deemoe404/surge-rules (LICENSE.sukka, LICENSE.v2fly)\n'
               + '\n'.join(sorted(rules))+'\n')
# Preserve exact vs suffix matching. Do not import arbitrary upstream regexes.
special = [
    'DOMAIN-WILDCARD,*-my.sharepoint.com',
    r'URL-REGEX,^http://www\.microsoft\.com/pki/',
    r'URL-REGEX,^http://www\.microsoft\.com/pkiops/',
]
entries = [('DOMAIN-SUFFIX,' + r[1:] if r.startswith('.') else 'DOMAIN,' + r)
           for r in sorted(rules)] + special
header = out.read_text().splitlines()[:2]
header[0] = header[0].replace('DOMAIN-SET', 'RULE-SET')
(base/'high-traffic.list').write_text('\n'.join(header + entries) + '\n')
readme = base/'README.md'
text = readme.read_text()
text, count = re.subn(r'<!-- counts -->.*', f'<!-- counts -->中国服务 {len(cn)} 条，大流量 {len(entries)} 条。', text)
if count != 1:
    raise ValueError('README count marker missing')
marker = '<!-- generated-rules -->'
if text.count(marker) != 1:
    raise ValueError('README rules marker missing or duplicated')
text = text.split(marker)[0] + marker + '\n'
for title, filename in [('中国服务 · DOMAIN-SET', 'direct.txt'),
                        ('大流量服务 · RULE-SET', 'high-traffic.list')]:
    rows = list(lines(base/filename))
    text += f'\n<details>\n<summary>{title}（{len(rows)} 条）</summary>\n\n'
    text += '```text\n' + '\n'.join(rows) + '\n```\n\n</details>\n'
readme.write_text(text)
print(len(entries), 'high traffic entries')
