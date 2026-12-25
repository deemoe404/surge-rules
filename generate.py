"""Build a Surge DOMAIN-SET from a local V2Fly checkout, without executing upstream code."""
import re
import sys
from check_conflicts import china_services
from pathlib import Path

base = Path(__file__).resolve().parent
data = Path(sys.argv[1])
if data.is_symlink():
    raise ValueError('Unexpected upstream data symlink')
source = data.resolve()
roots = (base/'companies.txt').read_text().split()
blocked = set('qcloud huaweicloud aliyun alibabacloud volcengine'.split())
shared = set('gitee.io aliyuncs.com myqcloud.com volces.com huaweicloud.com cloudfront.net amazonaws.com github.io pages.dev azurewebsites.net workers.dev akamaized.net qcloud.com'.split())
# Read complete product lists, even when a domain also occurs under a parent company.
# Lark-global contains mainland Feishu hosts, so split Lark by hostname instead.
overseas_lists = ['tiktok', 'bytedance-ai-!cn', 'webnovel', 'hoyoverse']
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

for key in overseas_lists:
    visit(key)
excluded = rules.copy()
rules.clear()
seen.clear()
for line in (base/'overseas.txt').read_text().splitlines():
    for host in line.partition('#')[0].split():
        if not re.fullmatch(r'[a-z0-9-]+(?:\.[a-z0-9-]+)+', host):
            raise ValueError(host)
        excluded.add('.'+host)
for key in roots:
    visit(key)
for line in (base/'extra.txt').read_text().splitlines():
    for item in line.partition('#')[0].split():
        kind, _, host = item.rpartition(':')
        if kind not in ('', 'full') or not re.fullmatch(r'[a-z0-9-]+(?:\.[a-z0-9-]+)+', host):
            raise ValueError(item)
        rules.add(('' if kind else '.') + host)
rules.update(china_services()[0])
suffixes = {r[1:] for r in excluded if r.startswith('.')}
rules = {rule for rule in rules if rule not in excluded and not matches(rule.lstrip('.'), suffixes)}
# Only suffix rules cover descendants. An exact rule also yields to a
# suffix for the same host. Check whole labels, never partial endings.
def redundant(rule, entries):
    labels = rule.lstrip('.').split('.')
    start = 1 if rule.startswith('.') else 0
    return any('.' + '.'.join(labels[i:]) in entries for i in range(start, len(labels)))


original = rules
rules = {r for r in original if not redundant(r, original)}
direct_suffixes = {r[1:] for r in rules if r.startswith('.')}
for removed in original - rules:
    if not matches(removed.lstrip('.'), direct_suffixes):
        raise ValueError('Lost direct coverage: ' + removed)
print(len(original - rules), 'redundant direct rules removed')


def hit(host):
    return host in rules or matches(host, direct_suffixes)


for host in 'icloud.com.cn p212-contacts.icloud.com.cn www.qq.com wechat.com douyin.com capcut.cn jianying.com feishu.cn larkoffice.com coze.cn trae.cn doubao.com bilibili.com iqiyi.com ctrip.com xiaohongshu.com mihoyo.com taobao.com dewu.com qidian.com www.dji.com www.bilibili.com www.sf-express.com www.cnki.net kimi.com www.baidu.com www.12306.cn gitee.com www.edu.cn www.ems.com.cn bambulab.com www.jlc.com www.byd.com www.wanfangdata.com.cn www.360.cn www.cctv.com'.split():
    if not hit(host):
        raise ValueError('missing '+host)
# Shared mail providers and exact campus endpoints, independent of local VPN overrides.
for host in (
    'edu.icoremail.net cmmail.icoremail.net mail.coremail.cn exmail.qq.com imap.exmail.qq.com '
    'qiye.163.com imaphz.qiye.163.com mail.10086.cn mail.189.cn mail.sina.com mail.sohu.com '
    'imap.qiye.aliyun.com alimail-cn-web.aliyuncs.com smtp.263.net imap.qy.tom.com mail.35.com '
    'mail.cstnet.cn mail.shiep.edu.cn mail.fudan.edu.cn mail.stu.ecnu.edu.cn imap.pku.edu.cn'
).split():
    if not hit(host):
        raise ValueError('missing mail endpoint ' + host)
for host in ('www.fudan.edu.cn', 'auth.pku.edu.cn', 'other.mail.shiep.edu.cn',
             'tenant.35.com', 'tenant.aliyuncs.com', 'imapw.263.net', 'spf.sg.aliyun.com',
             'outlook.office365.com', 'mail.google.com'):
    if hit(host):
        raise ValueError('unexpected mail coverage ' + host)
# Mainland portals only. Huawei's apex is an exact website entry.
for host in (
    'aliyun.com www.aliyun.com account.aliyun.com passport.aliyun.com signin.aliyun.com '
    'console.aliyun.com ecs.console.aliyun.com fecs.console.aliyun.com '
    'cloud.tencent.com console.cloud.tencent.com '
    'huaweicloud.com www.huaweicloud.com auth.huaweicloud.com console.huaweicloud.com '
    'volcengine.com www.volcengine.com console.volcengine.com'
).split():
    if not hit(host):
        raise ValueError('missing cloud portal ' + host)
for zone in shared | {'aliyun.com', 'volcengine.com', 'myhuaweicloud.com', 'alibabacloud.com', 'alicdn.com'}:
    if hit('tenant.' + zone):
        raise ValueError('unexpected cloud suffix ' + zone)
for host in ('bucket.oss-cn-hangzhou.aliyuncs.com', 'bucket.cos.ap-shanghai.myqcloud.com',
             'bucket.obs.cn-north-4.myhuaweicloud.com', 'bucket.tos-cn-beijing.volces.com',
             'obs.cn-north-4.huaweicloud.com', 'account.alibabacloud.com'):
    if hit(host):
        raise ValueError('unexpected cloud host ' + host)
for rule in excluded:
    if hit(rule.lstrip('.')):
        raise ValueError('overseas domain covered by a broader direct rule: '+rule)
for host in 'www.tiktok.com www.capcut.com open.larksuite.com example.cn www.example.edu.cn www.example.gov.cn www.microsoft.com.cn www.microsoft.com apple.com www.apple.com icloud.com github.com google.cn google.com openai.com chatgpt.com store.steampowered.com abc.com labsafe.shiep.edu.cn'.split()+sorted(shared - {'huaweicloud.com'}):
    if hit(host):
        raise ValueError('unexpected '+host)
if not 1500 < len(rules) < 15000:
    raise ValueError(len(rules))
print(len(roots),'roots,',len(seen),'lists,',len(rules),'rules')
(base/'direct.txt').write_text('# Generated from v2fly/domain-list-community (MIT, see LICENSE.v2fly)\n'+'\n'.join(sorted(rules))+'\n')
