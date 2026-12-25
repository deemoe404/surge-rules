import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from check_conflicts import CACHE, PKI, FILES, ROOT, check, overlap, parse


class ConflictTests(unittest.TestCase):
    def test_pairs(self):
        for first, second, result in [
            ('.icloud.com', 'DOMAIN,mask-api.icloud.com', True),
            ('Example.org', 'DOMAIN,example.org', True),
            ('.example.org', 'DOMAIN-SUFFIX,foo.example.org', True),
            ('example.org', 'DOMAIN-SUFFIX,foo.example.org', False),
            ('.example.org', 'DOMAIN,notexample.org', False),
            ('a-my.sharepoint.com', 'DOMAIN-WILDCARD,*-my.sharepoint.com', True),
            ('.sharepoint.com', 'DOMAIN-WILDCARD,*-my.sharepoint.com', True),
            ('.microsoft.com', 'URL-REGEX,' + sorted(PKI)[0], True),
            ('192.0.2.1', 'URL-REGEX,' + CACHE, True),
        ]:
            a, b = parse(first, FILES[0], 1), parse(second, FILES[2], 2)
            self.assertEqual(overlap(a, b), result)
            self.assertEqual(overlap(b, a), result)
        wild = lambda h: parse('DOMAIN-WILDCARD,' + h, FILES[2], 1)
        self.assertTrue(overlap(wild('*-my.example.org'), wild('*-a-my.example.org')))
        self.assertFalse(overlap(wild('*-my.example.org'), wild('*-docs.example.org')))

    def test_proxy_index(self):
        from check_conflicts import index_rules, conflicts
        rules = [parse('.example.com', FILES[0], 1),
                 parse('DOMAIN,api.other.com', FILES[1], 1),
                 parse('DOMAIN-WILDCARD,*-my.sharepoint.com', FILES[2], 1)]
        index = index_rules(rules)
        for row in ['.example.com', 'foo.example.com', '.other.com', 'other.com',
                    '.sharepoint.com', 'x-my.sharepoint.com', '.notexample.com']:
            rule = parse(row, 'proxy.txt', 1)
            self.assertCountEqual(conflicts(rule, index), [r for r in rules if overlap(rule, r)])

    def test_china_services(self):
        from check_conflicts import allowed, china_services
        entries, exceptions = china_services()
        self.assertTrue({'cn.bing.com', '.googleads-cn.com', 'support-cn.samsung.com'} <= entries)
        for row, parent, expected in [('cn.bing.com', '.bing.com', True),
                                      ('.cn.bing.com', '.bing.com', False),
                                      ('www.bing.com', '.bing.com', False),
                                      ('cn.bing.com', 'cn.bing.com', False),
                                      ('.googleads-cn.com', '.googleads-cn.com', False)]:
            self.assertEqual(allowed(parse(row, 'direct.txt', 1),
                                     parse(parent, 'proxy.txt', 1), exceptions), expected)

    def test_unsupported(self):
        for row in ('URL-REGEX,.*', 'DOMAIN-WILDCARD,a*.example.org', 'AND,unknown'):
            with self.assertRaises(ValueError):
                parse(row, FILES[2], 1)

    def test_real_lists_with_injected_overlap(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'mihomo').mkdir()
            (root / 'china-services.txt').write_bytes((ROOT / 'china-services.txt').read_bytes())
            for file in FILES:
                for name in (file, 'mihomo/' + Path(file).stem + '.list'):
                    (root / name).write_bytes((ROOT / name).read_bytes())
            for file in (FILES[2], 'mihomo/' + FILES[2]):
                with (root / file).open('a') as stream:
                    stream.write('DOMAIN-SUFFIX,icloud.com\n')
            with self.assertRaisesRegex(ValueError, 'mask-api.icloud.com'):
                check(root)
