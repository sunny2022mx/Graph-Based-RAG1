# GraphRAG 研究速递

在线页面：[https://sunny2022mx.github.io/Graph-Based-RAG1/](https://sunny2022mx.github.io/Graph-Based-RAG1/)

这是一个静态 GitHub Pages 论文速递站点，主题已经切换为 Graph-Based Retrieval-Augmented Generation。论文选择由 `config/graphrag_topic.json` 控制，包含 arXiv 检索词、关键词权重、排除词、收录数量和更新间隔。

## 本地更新

在仓库根目录运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\update_graphrag.ps1
```

这个命令会从 arXiv 查询候选论文，生成 `reports/latest.md`，然后重建首页、论文目录、时间线和论文详情页。首次只想确认页面结构时，可以使用内置种子论文：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\update_graphrag.ps1 -Offline
```

想让上游报告生成器提供自己的 Markdown 报告时，把报告保存为 `reports/latest.md`，然后运行：

```powershell
python .\scripts\publish_graphrag_site.py --skip-fetch
```

报告中只要有带 arXiv 链接的 Markdown 表格行即可被解析。推荐使用以下列顺序：优先级、论文、来源/类别、相关性、一句话判断。

## 修改主题相关性

编辑 `config/graphrag_topic.json`：

- `queries` 控制发给 arXiv 的检索表达式。
- `include_keywords` 的数字是命中后的加分权重。
- `exclude_keywords` 用于过滤明显不相关的结果。
- `max_papers_per_report` 控制每次报告最多收录多少篇。
- `update_every_days` 只影响站点显示和建议的任务周期。

如果觉得结果太宽泛，增加排除词或提高 `relevance_threshold`。如果结果太少，增加同义词或降低这个阈值。

## 每 3 天自动更新一次（Windows）

在 PowerShell 中把路径改成实际仓库位置，然后创建任务：

```powershell
$repo = (Resolve-Path "D:\keyan\graphrag-master\visual-ssl-digest-master").Path
$taskAction = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$repo\scripts\update_graphrag.ps1`" -Push"
schtasks /Create /SC DAILY /MO 3 /TN "GraphRAG paper digest" /TR $taskAction /ST 09:00 /F
```

这会在本机每天 09:00 检查一次，并以三天为间隔执行。`-Push` 会在该目录是 Git checkout 且配置了 remote 时提交并推送到 GitHub。只想在本地生成文件时去掉 `-Push`。电脑关机期间任务不会运行，重新开机后可在任务计划程序中打开“错过计划时尽快运行”。

查看或删除任务：

```powershell
schtasks /Query /TN "GraphRAG paper digest"
schtasks /Delete /TN "GraphRAG paper digest" /F
```

## 文件说明

- `config/graphrag_topic.json` 是主题和检索配置。
- `scripts/fetch_graphrag_report.py` 从 arXiv 拉取并排序论文。
- `scripts/build_graphrag_site.py` 生成静态页面。
- `scripts/publish_graphrag_site.py` 串联抓取、构建和 Git 提交。
- `scripts/update_graphrag.ps1` 是适合任务计划程序调用的入口。
- `reports/` 保存 `latest.md` 和按日期归档的报告。

原副本中的 Visual SSL 历史页面和资源仍保留在仓库中，但新的首页、目录、时间线和后续更新都由 GraphRAG 流程生成。
