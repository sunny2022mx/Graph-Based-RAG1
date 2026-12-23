# GraphRAG 研究速递

**[直接进入研究速递](https://sunny2022mx.github.io/Graph-Based-RAG1/)** · [检索 DBLP 论文库](https://sunny2022mx.github.io/Graph-Based-RAG1/pages/dblp.html) · [历期精读卡](https://sunny2022mx.github.io/Graph-Based-RAG1/pages/catalog.html) · [往期速递](https://sunny2022mx.github.io/Graph-Based-RAG1/pages/timeline.html)

跟踪 Graph-Based Retrieval-Augmented Generation、知识图谱、多跳检索与长期记忆。首页提供主文导读、快速摘要、我的进度和会议截止时间。已读、关注、略过和签到记录保存在当前浏览器中，不上传到 GitHub。可在论文目录按阅读状态筛选和取消略过。

## 每天更新

GitHub Actions 计划每天北京时间 **09:00**（UTC 01:00）检索，**11:17** 再检查一次。当天速递已上线就跳过，缺少报告时补跑检索，已有报告但尚未上线时只重新发布。两次定时运行共用同一检查，避免延迟触发时重复选编。无需打开电脑，GitHub 排队和 Pages 发布可能延迟。点击 [查看运行状态](https://github.com/sunny2022mx/Graph-Based-RAG1/actions/workflows/pages.yml) 可以查看日志，或在 main 分支选择 **Run workflow** 立即更新。

- [DBLP 的 GraphRAG 检索](https://dblp.org/search?q=GraphRAG) 使用 [DBLP 知识图谱](https://sparql.dblp.org/) 按题名匹配 GraphRAG，不区分大小写。只保留会议、期刊和预印本题录。同名版本合并后优先展示正式出版信息，并尽量保留 arXiv 链接。数据源与网页检索的索引时间和匹配规则可能不同。
- 每期最多选编 12 篇，通常选 6 篇有对应摘要的 DBLP 论文、3 篇 arXiv 补充论文和 3 篇基础论文。优先选往期未收录的论文，候选不足时可回顾往期。无对应 arXiv 摘要的题录仍可在 DBLP 论文库查找。
- 速递日期是选编日期。论文卡中标注 arXiv 首次提交日期，会议与期刊年份取自 DBLP。未配中文解读的新论文展示作者英文摘要节选和完整摘要。精读卡按 arXiv 编号去重，往期速递保留各期的选编内容。
- DBLP 暂不可用时沿用上次成功同步的题录并保留原日期。若仅 DBLP 同步成功，更新论文库并保留上期速递。两个来源都不可用时停止发布，网站保留上次成功部署的内容。

## 调整来源和时间

在 [主题配置](config/graphrag_topic.json) 中调整 DBLP 关键词 `dblp_query`、选读篇数 `dblp_picks`、arXiv 查询 `queries`、相关性权重与排除词。`editorial_overrides` 按 arXiv 编号保存中文解读。`daily_focus` 可按日期列出需要优先选入的 arXiv 编号，用于会议专题或重点论文；这些论文通过 arXiv 编号直接取回元数据，不依赖检索词命中。`venue_note` 是可选字段，用于显示会议录用或在审状态。`conference_deadlines` 管理会议和截止时间，提交前请核对会议官方页面。

[工作流](.github/workflows/pages.yml) 中的 `schedule` 决定实际触发时间。需要修改频率时同步更新页面显示和配置中的 `update_every_days`。普通代码推送只会重建并发布已有报告。定时运行和手动触发还会检索数据，提交更新到 main 并在同一次运行中发布。

## 本地预览

使用 Python 3.10 或更高版本，无需额外 Python 依赖。在仓库目录同步云端更新并从已有报告构建预览。

```powershell
git pull --ff-only
python -m unittest discover -s tests
python scripts/publish_graphrag_site.py --skip-fetch
python -m http.server 8000 --bind 127.0.0.1 --directory _site
```

访问 [本地预览](http://127.0.0.1:8000/)。去掉 `--skip-fetch` 可重新查询两个来源。若需要把本地生成的报告提交并推送到 main，运行 `python scripts/publish_graphrag_site.py --push`。代码和配置改动需单独提交。

`reports/dblp.json` 保存题录索引，`reports/YYYY-MM-DD.json` 保存各期选编，`data/papers.json` 保存本期数据。构建脚本只从这些日期报告选取速递与论文页，校验站内链接后把页面、样式和必要数据复制到 `_site/` 供 Pages 发布。
