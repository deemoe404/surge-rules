# Surge 中国企业域名清单

将 [V2Fly 社区](https://github.com/v2fly/domain-list-community) 中人工挑选的企业及产品列表转换为 Surge DOMAIN-SET。使用本仓库 main 分支的 direct.txt 原始文件地址作为订阅。每天北京时间 04:23 计划运行，也支持在 Actions 中手动运行。内容变化时才提交，校验失败时保留上次发布结果。

- companies.txt 列出上游入口，extra.txt 补充域名。修改后会触发更新。
- 递归展开 include，保留海外业务和广告等带属性条目。full 精确匹配，其余普通域名匹配自身和子域名。忽略正则、关键词和单标签顶级域名。
- 排除若干共享云分类及域名。企业分类是社区维护的近似值，可能漏收或包含第三方服务，不能作为法律归属证明。没有按国家 IP 或整个 .cn 后缀放行。
- 本地复现命令为 python3 generate.py /path/to/domain-list-community/data 。上游许可见 LICENSE.v2fly。
- 自动构建检查代表性域名、规则数和变化幅度。调整范围超过 20% 时请人工检查并同步提交生成文件。

## 覆盖范围

除了企业列表，也收录选定的中国科研、交通、电网和公共服务。extra.txt 按行业维护，支持 # 注释和 full: 精确域名。例：full:www.edu.cn 只匹配教育网门户，不会放行全部教育机构。没有 GeoIP 兜底；未命中时由使用者的下一条 Surge 规则决定。为降低共享托管误判，排除 gitee.io。

```ini
DOMAIN-SET,https://raw.githubusercontent.com/deemoe404/surge-cn-companies/main/direct.txt,DIRECT
```
