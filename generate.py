"""Build a Surge DOMAIN-SET from a local V2Fly checkout, without executing upstream code."""
import re
import sys
from pathlib import Path

base = Path(__file__).resolve().parent
data = Path(sys.argv[1])
if data.is_symlink():
    raise ValueError('Unexpected upstream data symlink')
source = data.resolve()
roots = (base/'companies.txt').read_text().split()
blocked = set('qcloud huaweicloud aliyun alibabacloud volcengine'.split())
shared = set('gitee.io aliyuncs.com myqcloud.com volces.com huaweicloud.com cloudfront.net amazonaws.com github.io pages.dev azurewebsites.net workers.dev akamaized.net qcloud.com'.split())
seen, rules = set(), set()
def matches(name, suffixes):
    return any(name == x or name.endswith('.'+x) for x in suffixes)

def visit(key):
    if key in seen or key in blocked:
        return
    path = source/key
    if not re.fullmatch('[a-z0-9_!-]+', key) or path.is_symlink():
        raise ValueError(key)
    seen.add(key)
    for raw in path.read_text().splitlines():
        parts = raw.partition('#')[0].split()
        if not parts:
            continue
        token = parts[0].lower()
        if token.startswith('include:'):
            if len(parts)!=1:
                raise ValueError(raw)
            visit(token[8:])
            continue
        if token.startswith(('regexp:', 'keyword:')):
            continue
        kind, _, host = token.rpartition(':')
        if kind not in ('', 'domain', 'full'):
            raise ValueError(raw)
        host = host.encode('idna').decode().lower()
        if len(host)>253 or not all(re.fullmatch('[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',label) for label in host.split('.')):
            raise ValueError(host)
        if '.' not in host or host in {'com.cn','net.cn','org.cn','co.uk','com.hk','com.tw','com.au','co.jp'} or matches(host,shared):
            continue
        rules.add(('' if kind=='full' else '.')+host)

for key in roots:
    visit(key)
for line in (base/'extra.txt').read_text().splitlines():
    for item in line.partition('#')[0].split():
        kind, _, host = item.rpartition(':')
        if kind not in ('', 'full') or not re.fullmatch(r'[a-z0-9-]+(?:\.[a-z0-9-]+)+', host):
            raise ValueError(item)
        rules.add(('' if kind else '.') + host)
def hit(host):
    return host in rules or matches(host,{r[1:] for r in rules if r.startswith('.')})
for host in 'www.qq.com wechat.com aliexpress.com tiktok.com www.dji.com www.bilibili.com www.sf-express.com www.cnki.net kimi.com www.baidu.com www.12306.cn gitee.com www.edu.cn www.ems.com.cn bambulab.com www.jlc.com www.byd.com www.wanfangdata.com.cn www.360.cn www.cctv.com'.split():
    if not hit(host):
        raise ValueError('missing '+host)
for host in 'example.cn www.example.edu.cn www.example.gov.cn www.microsoft.com.cn www.microsoft.com apple.com www.apple.com icloud.com github.com google.cn google.com openai.com chatgpt.com store.steampowered.com abc.com labsafe.shiep.edu.cn'.split()+list(shared):
    if hit(host):
        raise ValueError('unexpected '+host)
if not 1500 < len(rules) < 15000:
    raise ValueError(len(rules))
print(len(roots),'roots,',len(seen),'lists,',len(rules),'rules')
(base/'direct.txt').write_text('# Generated from v2fly/domain-list-community (MIT, see LICENSE.v2fly)\n'+'\n'.join(sorted(rules))+'\n')
