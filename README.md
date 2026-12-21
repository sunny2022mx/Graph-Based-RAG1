# GraphRAG 研究速递

在线阅读：[https://sunny2022mx.github.io/Graph-Based-RAG1/](https://sunny2022mx.github.io/Graph-Based-RAG1/)

这是一个面向 Graph-Based Retrieval-Augmented Generation 的静态论文研究站。首页包含当期主线、快速摘要、我的进度、论文列表和会议投稿截止提醒。每篇论文提供快速摘要以及问题、方法、贡献、实验和阅读边界等信息。

## 本地更新并发布

在仓库目录运行以下命令。它会查询 arXiv、生成报告和网页、提交改动，并在指定 `-Push` 时推送到 GitHub。

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\update_graphrag.ps1 -Push
```

如果只想重建本地网页，可以去掉 `-Push`。如果只想用配置里的三篇基础论文检查样式，可以加 `-Offline`。

## 每三天自动更新

可用 Windows 任务计划程序每三天运行一次。将路径替换为仓库实际位置，并确保电脑届时开机且 GitHub 凭据可用于推送。

```powershell
$repo = (Resolve-Path "D:\keyan\graphrag-master\visual-ssl-digest-master").Path
$taskAction = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$repo\scripts\update_graphrag.ps1`" -Push"
schtasks /Create /SC DAILY /MO 3 /TN "GraphRAG paper digest" /TR $taskAction /ST 09:00 /F
```

查看或删除任务：

```powershell
schtasks /Query /TN "GraphRAG paper digest"
schtasks /Delete /TN "GraphRAG paper digest" /F
```

## 调整主题和投稿提醒

编辑 `config/graphrag_topic.json` 中的查询词、关键词权重、排除词、每期数量和更新间隔。`conference_deadlines` 控制首页上的会议名称、投稿日期、时区、等级和官方链接。日期会显示倒计时，未知日期会标为待公布。会议信息可能变化，投稿前请再次查看官方页面。

论文阅读状态、签到日期和偏好保存在访问者当前浏览器的本地存储中，不会上传到 GitHub。

## 页面生成

- `scripts/fetch_graphrag_report.py` 查询 arXiv 并构建结构化摘要字段。
- `scripts/build_graphrag_site.py` 生成首页、当期速递、目录、时间线和论文阅读卡。
- `scripts/publish_graphrag_site.py` 串联抓取、构建和 Git 发布。
- `data/papers.json` 保存当期结构化论文数据。
