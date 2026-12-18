# Surge 中国企业与大流量服务域名清单

将 [V2Fly 社区](https://github.com/v2fly/domain-list-community) 中人工挑选的企业及产品列表转换为 Surge DOMAIN-SET。使用本仓库 main 分支的 direct.txt 原始文件地址作为订阅。每天北京时间 04:23 计划运行，也支持在 Actions 中手动运行。内容变化时才提交，校验失败时保留上次发布结果。

- companies.txt 列出上游入口，extra.txt 补充域名。修改后会触发更新。
- 递归展开 include，按产品排除海外业务，其他属性（如广告）不单独过滤。full 精确匹配，其余普通域名匹配自身和子域名。忽略正则、关键词和单标签顶级域名。
- 排除若干共享云分类及域名。企业分类是社区维护的近似值，可能漏收或包含第三方服务，不能作为法律归属证明。没有按国家 IP 或整个 .cn 后缀放行。
- 本地复现命令为 python3 generate.py /path/to/domain-list-community/data 。上游许可见 LICENSE.v2fly。
- 自动构建检查代表性域名、规则数和变化幅度。调整范围超过 20% 时请人工检查并同步提交生成文件。

## 覆盖范围

除了企业列表，也收录选定的中国科研、交通、电网和公共服务。extra.txt 按行业维护，支持 # 注释和 full: 精确域名。例：full:www.edu.cn 只匹配教育网门户，不会放行全部教育机构。没有 GeoIP 兜底；未命中时由使用者的下一条 Surge 规则决定。为降低共享托管误判，排除 gitee.io。

```ini
DOMAIN-SET,https://raw.githubusercontent.com/deemoe404/surge-cn-companies/main/direct.txt,DIRECT
```

## 海外独立产品

以产品分流为准，不推断法律上的公司控制关系。自动扣除上游 tiktok、bytedance-ai-!cn、webnovel、hoyoverse 及其子列表，另在 overseas.txt 按域名后缀排除国际产品。清单作用于全部输入，未命中直连的请求由用户的后续规则处理。修改该文件会触发构建。如上级直连后缀重新覆盖排除项，构建会失败。

保留抖音、剪映 capcut.cn、飞书 larkoffice.com 等国内服务。不能将所有 @!cn、海外品牌官网、共用 CDN 或含 lark 的域名一概删除。DOMAIN-SET 无法为直连父域单独例外放行，例如 wetv.qq.com 仍受 qq.com 覆盖。微信、携程等国内外版本共用的基础设施可能继续直连。

## 大流量服务独立订阅

<!-- counts -->中国服务 3360 条，大流量 189 条。

第二份清单使用 Surge RULE-SET 格式。建议保留校园网、私网和本地设备规则，在其后按以下顺序配置。已有中国企业清单时只保留一份。切换 High Traffic 不影响中国企业规则。Surge 按域名匹配，不测量文件大小，同域的小请求也会一起切换。

```ini
[Proxy Group]
High Traffic = select, DIRECT, United State

[Rule]
DOMAIN-SET,https://raw.githubusercontent.com/deemoe404/surge-cn-companies/main/direct.txt,DIRECT
RULE-SET,https://raw.githubusercontent.com/deemoe404/surge-cn-companies/main/high-traffic.list,High Traffic
FINAL,United State,dns-failed
```

假设已有 United State 策略组。默认直连，下载慢时可手动切换。新版已包含 SharePoint 个人站点通配符和微软 HTTP 路径 /pki/、/pkiops/ 两条正则。迁移时替换旧订阅并移除这三条本地特例，保留策略组。旧版 high-traffic.txt 继续作为纯域名兼容输出，无需同时订阅。

- high-extra.txt 保留原有 Apple 系统更新、App Store、iTunes、iCloud、OneDrive 和 Steam 特例，补充 NVIDIA、AMD、Intel、JetBrains、Adobe、Autodesk 部分下载主机。Bambu Lab 由中国企业清单处理。OrcaSlicer 的 GitHub 下载继续走原代理。
- high-exclude.txt 按域名及其子域排除。新增更宽的后缀覆盖受保护域名时生成失败。手动条目以点开头匹配后缀，否则精确匹配。按服务选取，不保证每个地区、运营商和 CDN 均能直连。
- 每日从 [Sukka Microsoft CDN](https://ruleset.skk.moe/List/non_ip/microsoft_cdn.conf)、[Game Download](https://ruleset.skk.moe/List/domainset/game-download.conf) 和 [V2Fly 游戏下载](https://github.com/v2fly/domain-list-community/blob/master/data/category-game-platforms-download) 更新。仅保留 high.py 中明确列出的特殊规则、去重并检查关键域名和规则数量。未引入通用大文件列表。上游获取或校验失败时不发布异常清单。
- 本地生成时将前两份原文分别保存为临时目录下的 microsoft_cdn、game-download，执行 `python3 high.py /path/to/domain-list-community/data /path/to/临时目录`。先生成 direct.txt。修改版 high-traffic.list、high-traffic.txt 和 high.py 以 AGPL-3.0-only 提供，见 LICENSE.sukka。原始 [SukkaW/Surge](https://github.com/SukkaW/Surge) 与 V2Fly 的许可及来源应随分发保留。中国企业清单仍独立生成。
