"""Build classical text providers and optionally a standalone Verge profile."""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'mihomo'


def convert(source):
    lines = []
    skipped = 0
    for row in (ROOT / source).read_text(encoding='utf-8').splitlines():
        if not row or row.startswith('#'):
            lines.append(row)
        elif source in ('direct.txt', 'proxy.txt'):
            if row.startswith('.'):
                lines.append('DOMAIN-SUFFIX,' + row[1:])
            else:
                lines.append('DOMAIN,' + row)
        elif row.startswith('URL-REGEX,'):
            skipped += 1
        elif row.startswith(('DOMAIN,', 'DOMAIN-SUFFIX,', 'DOMAIN-WILDCARD,')):
            lines.append(row)
        else:
            raise ValueError(f'Unsupported rule in {source}: {row}')
    if skipped:
        print(f'{source}: skipped {skipped} URL-REGEX rules')
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--standalone', type=Path, help='write a new local profile with embedded rules')
    args = parser.parse_args()
    profile = (OUT / 'verge.yaml').read_text(encoding='utf-8')
    prefix, providers = profile.split('\nrule-providers:\n')
    providers, rules = providers.split('\nrules:\n')
    for name, source in [('cn-services', 'direct.txt'), ('apple-intelligence', 'apple-intelligence.list'),
                         ('downloads', 'high-traffic.list'),
                         ('transfers', 'high-traffic-proxy.list'), ('overseas', 'proxy.txt')]:
        lines = convert(source)
        target = OUT / Path(source).with_suffix('.list')
        if f'/{target.name}\n' not in providers:
            raise ValueError(f'Missing provider URL for {name}')
        target.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        marker = f'  - RULE-SET,{name},'
        before, rest = rules.split(marker)
        policy, after = rest.split('\n', 1)
        rules = before + ''.join(
            f'  - {row},{policy}\n' if row and not row.startswith('#') else row + '\n'
            for row in lines
        ) + after
    if args.standalone:
        with args.standalone.open('x', encoding='utf-8') as output:
            output.write(prefix + '\nrules:\n' + rules)


if __name__ == '__main__':
    main()
