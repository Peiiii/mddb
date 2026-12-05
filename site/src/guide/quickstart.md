# 快速开始

本页从零开始：创建一份 Markdown 数据库，发现结构，查询，**预览修改、保存、回查**，最后打开本机工作空间。先完成 [安装](/guide/installation)。

## 1. 创建起始文件

```sh
mddb init notebook.md
```

`init` 会写入一份起始模板并打印文件名。**如果文件已存在，它会拒绝覆盖并以退出码 1 结束。**

生成的 `notebook.md` 就是一份普通 Markdown，你可以随时用编辑器打开。它的内容来自安装包内的模板：

<<< ../../../mddb/assets/quickstart.md{md}

这份文件同时包含 Frontmatter 属性、命名段落 `summary`、JSON 对象 `goals`、带主键和类型的表格 `tasks`，以及命名清单 `signoff`。

## 2. 发现结构

```sh
mddb tables notebook.md
```

```text
name   source  rows  columns
tasks  anchor  2     id:INTEGER, title:TEXT, status:TEXT
```

```sh
mddb inspect notebook.md --format json
```

```json
[{"path": "meta.status", "kind": "meta", "detail": "str"}, {"path": "meta.owner", "kind": "meta", "detail": "str"}, {"path": "sections.summary", "kind": "section", "detail": "1 lines"}, {"path": "objects.goals", "kind": "object", "detail": "json"}, {"path": "tables.tasks", "kind": "table", "detail": "2 rows, 3 columns"}, {"path": "lists.signoff", "kind": "list", "detail": "0/2"}]
```

`tables` 报告的表名就是 SQL 中使用的名字；`inspect` 列出所有可寻址的路径。

## 3. 查询

```sh
mddb query notebook.md 'SELECT id,title,status FROM tasks' --format json
```

```json
[{"id": 1, "title": "Test the CLI", "status": "TODO"}, {"id": 2, "title": "Review the changes", "status": "TODO"}]
```

`query` 是只读的，支持 `WHERE`、`JOIN`、聚合、`WITH` 等 SQLite 查询。`--format` 可选 `table`（默认）、`json`、`csv`、`md`。

## 4. 预览修改

```sh
mddb exec notebook.md "UPDATE tasks SET status='DONE' WHERE id=1" --dry-run
```

```diff
 <!-- mddb:table name=tasks pk=id schema="id:int,title:text,status:text" -->
-| id | title | status |
-| --- | --- | --- |
-| 1 | Test the CLI | TODO |
-| 2 | Review the changes | TODO |
+| id  | title              | status |
+| --- | ------------------ | ------ |
+| 1   | Test the CLI       | DONE   |
+| 2   | Review the changes | TODO   |
```

`--dry-run` 只输出统一差异，**不写文件**。可以看到：只有目标表格发生变化（这张表会被重新对齐排版），表格之外的内容保持不变。

## 5. 保存并回查

确认差异符合预期后，去掉 `--dry-run` 再执行一次。保存成功时没有输出，退出码为 0：

```sh
mddb exec notebook.md "UPDATE tasks SET status='DONE' WHERE id=1"
mddb query notebook.md 'SELECT status FROM tasks WHERE id=1' --format json
```

```json
[{"status": "DONE"}]
```

::: tip 为什么一定要回查
`--dry-run` 和保存是两次独立调用，**各自读取一次新的文件快照**；预览不会“锁定”版本。如果两次调用之间有人改了文件，保存的结果可能和预览不同。回查是确认修改真正落盘的证据。需要把保存严格绑定到某次预览时，请使用 [资源 API](/guide/safe-writes)。
:::

## 6. 读写其它内容

```sh
# 读取对象中的嵌套值
mddb get notebook.md objects.goals.limits.target_ms --format json   # 300
# 读取命名段落（默认 raw 输出纯文本）
mddb get notebook.md sections.summary

# 修改 Frontmatter：默认写字符串；--json 则按 JSON 解析
mddb set notebook.md meta.status REVIEW --dry-run
mddb set notebook.md objects.goals.limits.target_ms 250 --json --dry-run

# 命名清单：勾选、取消、追加
mddb list check notebook.md signoff 'Tests pass' --dry-run
mddb list add notebook.md signoff 'Docs updated' --dry-run
```

每条命令都可以先 `--dry-run` 预览，再去掉它保存。

## 7. 打开本机工作空间

```sh
mddb workspace --directory ./notes --seed --port 8772
```

打开终端打印的回环地址（默认 `http://127.0.0.1:8772`）。`--seed` 只补入缺失的示例文档，不覆盖已有文件；去掉它就只打开目录、不添加示例。界面目前为中文。

工作空间的用法见 [本机工作空间](/guide/workspace)。

## 退出码

| 退出码 | 含义 |
| --- | --- |
| 0 | 成功 |
| 1 | 运行或校验失败（如 SQL 错误、文件已存在、版本冲突） |
| 2 | 命令行参数无效 |

## 下一步

- [Markdown 数据格式](/guide/markdown-format)：如何声明表名、主键、类型和命名区域。
- [Agent 与 Skill](/guide/agent)：把这套流程交给 Agent。
- [CLI 命令参考](/reference/cli)。
