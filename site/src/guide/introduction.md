# 介绍

MDDB 是一份 **人可以直接编辑、Agent 可以结构化读写的 Markdown 数据库**。你仍然在任何文本编辑器和 Git 中维护原始 `.md` 文件；MDDB 在每次操作时读取这份文件，把其中的表格投影成内存中的 SQLite 数据库，执行查询或修改，再把修改局部写回 Markdown。

不存在单独的持久数据库文件。你手工编辑的内容，下一次读取时立即可见。

## 一份文件里可以有什么

同一份 Markdown 中，下面这些内容可以共存，并分别通过不同的接口访问：

| 内容 | 在 Markdown 中的样子 | 访问方式 |
| --- | --- | --- |
| 表格 | 普通管道表格，可加 `<!-- mddb:table … -->` 注释声明名称、主键、类型 | `mddb query` / `mddb exec`（SQL），工作空间表格视图 |
| 文档属性 | 文件开头的 YAML Frontmatter | `meta.status` 等路径 |
| 命名段落 | `<!-- mddb:section name=summary -->` 包围的文本 | `sections.summary` |
| 对象 | `<!-- mddb:object name=goals format=json -->` 后的 JSON/YAML 代码块 | `objects.goals.limits.target_ms` |
| 命名清单 | `<!-- mddb:list name=signoff -->` 后的任务清单 | `mddb list check`、`uncheck`、`add` |
| 普通列表、待办 | 普通 `-` 列表或 `- [ ]` 任务列表 | 工作空间与本机资源 API |
| 标题、段落及其它 | 普通 Markdown | 工作空间文本块；不支持的语法只读保留 |

详细写法见 [Markdown 数据格式](/guide/markdown-format)。

## 三种使用方式

1. **命令行（CLI）**：`mddb query`、`mddb exec`、`mddb get`、`mddb set` 等，适合脚本和 Agent。见 [快速开始](/guide/quickstart) 与 [CLI 命令参考](/reference/cli)。
2. **本机工作空间**：`mddb workspace --directory ./notes` 在浏览器里编辑文档中的文本、列表、待办和表格。见 [本机工作空间](/guide/workspace)。
3. **本机资源 API**：工作空间里每个列表、待办列表或表格都可以登记成拥有稳定 ID 的资源，Agent 通过 HTTP 对单个资源做“预览—保存—回查”。见 [本机资源 API](/reference/resource-api)。

配套的 [Agent Skill](/guide/agent) 把这些规则教给 Agent。

## 核心原则

- **Markdown 是唯一持久来源**：MDDB 不在其它地方保存数据，也不建立持久索引。
- **窄范围修改**：一次 `exec` 只修改一张表；表格以外的所有字节保持不变（被修改的那张表会被重新排版对齐）。
- **先预览，再保存，再回查**：CLI 用 `--dry-run` 输出差异而不写文件；资源 API 用 `/preview` 端点。保存之后读取受影响的值，作为完成的证据。
- **写入有冲突保护**：写入会检查源文件哈希与 inode，加锁并原子替换。资源 API 的写入还必须带上最新的 `revision`，过期即返回 HTTP 409。详见 [预览、保存与版本冲突](/guide/safe-writes)。
- **未知语法不丢失**：无法识别的 Markdown、嵌套列表、代码和 HTML 以只读原文保留，不会被执行或静默删除。

## 当前版本与边界

当前正式版为 **0.1.0**，npm 包名 `@peiiii/mddb`，Python 分发名 `mddb-agent`。

- 面向 **单个 UTF-8 文件、小数据量、低并发** 的本机场景。
- 支持 **macOS 和 Linux**；Windows 用户可以使用 WSL，首版 **不支持原生 Windows**。
- 不提供跨文件事务、持久索引、多人账号与权限、网络共享，也不承诺完整的 CommonMark 富文本编辑。
- 不遵守锁的外部编辑器，仍可能在“最终核验”与“原子替换”之间的极短窗口内竞争。重要文件请保留 Git 历史。

更多问题见 [边界与常见问题](/guide/faq)。

## 下一步

- [安装 MDDB](/guide/installation)
- [五分钟快速开始](/guide/quickstart)
