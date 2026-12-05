---
layout: home
title: MDDB 文档
titleTemplate: false

hero:
  name: MDDB
  text: 可以查询、编辑并交给 Agent 的 Markdown 数据库
  tagline: Markdown 文件是唯一持久来源。用 SQL 查询表格，用结构化动作修改列表和待办，先预览再保存，然后回查。
  image:
    src: /logo.svg
    alt: MDDB
  actions:
    - theme: brand
      text: 打开在线工作空间
      link: https://mddb.peiiii.com/demos/workspace/
    - theme: alt
      text: 查看使用文档
      link: /guide/introduction
    - theme: alt
      text: Agent 与 Skill
      link: /guide/agent

features:
  - icon: 📄
    title: 文件就是数据库
    details: 没有额外的数据库文件。表格在每次操作时投影到内存 SQLite，修改只改写目标区域，其余字节保持原样。
    link: /guide/introduction
    linkText: 了解原理
  - icon: 🔍
    title: SQL 查询与写回
    details: SELECT、JOIN、聚合可以直接用；INSERT/UPSERT、UPDATE、DELETE、ADD COLUMN 先用 --dry-run 看差异，再保存。
    link: /reference/cli
    linkText: CLI 参考
  - icon: ✅
    title: 列表与表格分开管理
    details: 列表和待办管理“条目”，表格管理“字段与记录”。两类资源的动作互不混用，避免误改数据结构。
    link: /guide/lists-and-tables
    linkText: 区别在哪里
  - icon: 🖥️
    title: 本机工作空间
    details: 在浏览器里编辑文本、列表、待办和多视图表格。每个集合可以有稳定的独立地址和资源 API，仅监听本机回环地址。
    link: /guide/workspace
    linkText: 打开工作空间
  - icon: 🤖
    title: 给 Agent 的 Skill
    details: 内置 Agent Skill，教会 Agent 发现结构、预览修改、保存并回查，遇到版本冲突时重新读取而不是盲目重试。
    link: /guide/agent
    linkText: 安装 Skill
  - icon: 🧪
    title: 三个合成数据示例
    details: 项目进度板、费用报告和检索回归实验室，展示同一份 Markdown 如何同时支撑 SQL、报告和交互应用。
    link: /examples/
    linkText: 打开在线 Demo
---

## 一分钟体验

需要 macOS 或 Linux、Python 3.10+；通过 npm 安装另需 Node.js 18+。

```sh
npm install -g @peiiii/mddb
mddb init notebook.md
mddb query notebook.md 'SELECT id,title,status FROM tasks' --format json
mddb exec notebook.md "UPDATE tasks SET status='DONE' WHERE id=1" --dry-run   # 只预览，不写文件
mddb exec notebook.md "UPDATE tasks SET status='DONE' WHERE id=1"             # 保存
mddb query notebook.md 'SELECT status FROM tasks WHERE id=1' --format json    # 回查
```

继续阅读 [快速开始](/guide/quickstart)，或者直接 [启动本机工作空间](/guide/workspace)。

::: tip 给 AI Agent
把 [`https://mddb.peiiii.com/llms.txt`](https://mddb.peiiii.com/llms.txt) 交给 Agent：它索引了原始 Skill、CLI 约定和资源 API 约定。详见 [AI 访问与 Skill 安装](/guide/ai-access)。
:::

::: info 文档与在线 Demo
本站提供公开文档和使用合成数据的独立演示页。演示中的修改只保存在当前浏览器。MDDB 的工作空间与资源 API 运行在你自己的电脑上（默认 `http://127.0.0.1:8772`），本站不会接收、存储或代理你的任何文档。
:::
