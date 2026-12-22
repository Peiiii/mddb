# CLI 命令参考

`mddb --help` 列出已安装版本的全部命令。所有 `FILE` 参数都指向 **一个 UTF-8 Markdown 文件**。JSON 输出使用真正的布尔值和 `null`。

本页上半部分是中文速查，参数与源码 `mddb/cli.py` 一致；下半部分 [规范原文](#规范原文) 直接引用仓库中的 `docs/cli.md`，二者如有出入以规范原文和 `mddb --help` 为准。

## 全局

| 用法 | 说明 |
| --- | --- |
| `mddb --version` | 打印版本号 |
| `mddb --help` | 列出命令；`mddb 命令 --help` 查看单个命令 |

## 创建与发现

| 命令 | 说明 |
| --- | --- |
| `mddb init FILE` | 写入起始模板并打印文件名；文件已存在时拒绝覆盖 |
| `mddb tables FILE` | 列出表名、来源、行数、字段与推断类型 |
| `mddb inspect FILE [--format table\|json]` | 列出所有可寻址路径（`meta.*`、`sections.*`、`objects.*`、`tables.*`、`lists.*`） |
| `mddb dump FILE [--format json]` | 输出完整命名空间 JSON |

## 查询与修改表格

| 命令 | 说明 |
| --- | --- |
| `mddb query FILE SQL [--format table\|json\|csv\|md]` | 只读 SQLite 查询，默认 `table` 格式 |
| `mddb exec FILE SQL [--dry-run]` | 单表单语句修改：INSERT/UPSERT、UPDATE、DELETE、ALTER TABLE … ADD COLUMN |

```sh
mddb query notebook.md 'SELECT id,title,status FROM tasks' --format json
mddb exec notebook.md "INSERT INTO tasks (id,title,status) VALUES (3,'Write docs','TODO')" --dry-run
mddb exec notebook.md "ALTER TABLE tasks ADD COLUMN owner TEXT" --dry-run
```

一次只能执行一条语句；多条语句会以退出码 1 失败。

## 读写路径

| 命令 | 说明 |
| --- | --- |
| `mddb get FILE PATH [--format raw\|json]` | 读取元数据、段落、对象、表格或清单投影。默认 `raw`：字符串原样输出，其它值输出 JSON |
| `mddb set FILE PATH VALUE [--json] [--dry-run]` | 在可写的 `meta.*`、`sections.*`、`objects.*` 路径写值。默认写字符串；`--json` 把 VALUE 按 JSON 解析 |

```sh
mddb get notebook.md objects.goals.limits.target_ms --format json
mddb set notebook.md objects.goals.limits.target_ms 250 --json --dry-run
mddb set notebook.md sections.summary 'Ship the docs site.' --dry-run
```

## 命名清单

| 命令 | 说明 |
| --- | --- |
| `mddb list check FILE NAME TEXT [--dry-run]` | 勾选命名清单中文本完全匹配的条目 |
| `mddb list uncheck FILE NAME TEXT [--dry-run]` | 取消勾选 |
| `mddb list add FILE NAME TEXT [--done] [--dry-run]` | 追加条目；`--done` 表示直接以已完成状态添加 |

只适用于带 `<!-- mddb:list name=… -->` 标记的清单。普通列表请用 [资源 API](/reference/resource-api)。

## 报告与服务

| 命令 | 说明 |
| --- | --- |
| `mddb render FILE --template TEMPLATE -o OUTPUT` | 把数据快照嵌入 HTML 模板，写到 OUTPUT（也可写作 `--output`） |
| `mddb serve FILE --template TEMPLATE [--host HOST] [--port PORT]` | 只读实时视图，默认 `127.0.0.1:8765` |
| `mddb worker` | 从标准输入逐行读取 JSON 请求，每行返回一个 JSON 响应。输入结束后退出，不监听网络端口 |
| `mddb workspace --directory DIRECTORY [--port PORT] [--seed]` | 本机块工作空间与资源 API，默认端口 `8772`，只监听回环地址 |

见 [报告与只读视图](/guide/reports) 与 [本机工作空间](/guide/workspace)。

## Agent Skill

| 命令 | 说明 |
| --- | --- |
| `mddb skill path` | 打印安装包自带 Skill 的目录 |
| `mddb skill install --target DIRECTORY` | 把 Skill 安装到 `DIRECTORY/mddb`；已有不同内容时拒绝覆盖 |

## 预览与保存

`exec`、`set`、`list` 都支持 `--dry-run`：输出统一差异，不写文件。去掉 `--dry-run` 即保存，成功时没有输出。**每次 CLI 调用都读取新的文件快照**，之前的 dry-run 不会锁定之后调用的版本；需要把保存绑定到某次预览时，请使用 [资源 API](/guide/safe-writes)。

## 退出码

| 退出码 | 含义 |
| --- | --- |
| `0` | 成功 |
| `1` | 运行或校验失败 |
| `2` | 命令行参数无效 |

## 规范原文

以下内容直接引用自仓库 [`docs/cli.md`](https://github.com/Peiiii/mddb/blob/main/docs/cli.md)（英文），随仓库更新。

<div class="canonical">

<!--@include: ../../../docs/cli.md{3,}-->

</div>
