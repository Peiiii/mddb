# Markdown 数据格式

MDDB 读取的是普通 UTF-8 Markdown 文件。大部分内容不需要任何标记；只有当你想给表格命名、声明主键和类型，或者让一段文本、一个对象、一个清单可以按路径寻址时，才在它前面加一行 HTML 注释。这些注释在任何 Markdown 渲染器里都不可见。

规范原文（英文）见 [CLI 参考中的格式约定](/reference/cli#规范原文)。

## 表格

普通管道表格无需标记即可查询：

```markdown
## 采购

| 物品 | 数量 |
| --- | --- |
| 显示器 | 2 |
```

- **表名**：取最近的标题；多个表格得到相同名字时，CLI 会报告消歧后的名字（如两个“采购”标题下的表格分别是 `采购_1`、`采购_2`）。以 `mddb tables FILE` 的输出为准。
- 文件中只有一张表时，还可以使用别名 `t` 和基于文件名的别名。
- 含空格或特殊字符的名字，在 SQL 中用双引号引用：`SELECT * FROM "Sign off"`。

用相邻的注释显式声明名称、主键和类型：

```markdown
<!-- mddb:table name=tasks pk=id schema="id:int,title:text,status:text" -->
| id | title | status |
| --- | --- | --- |
| 1 | Review | TODO |
```

### 类型

| 声明 | 含义 |
| --- | --- |
| `int` / `integer` | 整数 |
| `real` / `float` | 浮点数 |
| `text` | 文本 |
| `bool` / `boolean` | 布尔 |

没有声明时，根据非空单元格推断类型。空单元格是 SQL `NULL`。非有限数字、BLOB 和 NUL 字符不能写入。转义的管道符 `\|`、反斜杠和换行可以通过支持的编码往返保存。

### SQL 能做什么

- 查询：`SELECT`、`JOIN`、聚合、`WITH` 等只读 SQLite 查询（`mddb query`）。
- 修改：每次一条语句、一张表——`INSERT`/`UPSERT`、`UPDATE`、`DELETE`、`ALTER TABLE … ADD COLUMN`（`mddb exec`）。
- 修改会保留目标表格之外的所有字节，但会 **重新排版目标表格**（对齐列宽）。
- 只在临时 SQLite 结构中添加的约束不会持久化到之后的读取；并不是所有 SQLite 结构变更都能保存进 Markdown。

## Frontmatter 属性

文件开头的 YAML Frontmatter 用 `meta.` 路径访问，可以嵌套：

```markdown
---
status: DRAFT
release:
  version: 1.2.0
---
```

```sh
mddb get notebook.md meta.release.version
mddb set notebook.md meta.status REVIEW --dry-run
```

`set` 默认把值写成字符串；加 `--json` 时按 JSON 解析（例如数字、布尔、对象）。

## 命名段落

```markdown
<!-- mddb:section name=summary -->
Ship a small, verifiable first release.
<!-- /mddb:section -->
```

路径为 `sections.summary`。

## 对象（JSON / YAML）

在 fenced 代码块前加注释即可把它作为对象：

````markdown
<!-- mddb:object name=goals format=json -->
```json
{"limits":{"target_ms":300},"release":"demo"}
```
````

路径为 `objects.goals`，支持嵌套键和数字数组下标（用点分隔，从 0 开始），例如 `objects.goals.limits.target_ms`、`objects.goals.items.0.name`。方括号写法 `items[0]` 不受支持。

## 命名清单

```markdown
<!-- mddb:list name=signoff -->
- [ ] Tests pass
- [ ] Review complete
```

路径为 `lists.signoff`，可以用 `mddb list check|uncheck|add` 按精确文本操作。没有这个标记的普通列表通过工作空间和资源 API 管理，见 [列表、待办与表格](/guide/lists-and-tables)。

## 资源 ID 标记

工作空间登记过的列表、待办或表格前面会有：

```markdown
<!-- mddb:block id=0123456789abcdef0123456789abcdef -->
```

这是该集合稳定地址的来源。移动集合时连同这一行一起移动；不要把它复制到其它集合或文件中，否则会产生重复 ID 错误。

## YAML 子集

YAML 支持的是面向配置数据的 **文档化子集**，不是完整的 YAML 实现：映射、序列、字符串/数字/布尔/null 标量。不支持的写法会明确报错，而不是被猜测解析。一个格式错误的可选区域，不会影响只查询表格的旧接口。

## 不支持的内容

工作空间无法结构化编辑的内容——嵌套列表、代码块、HTML、脚注、数学公式等——都会以 **只读原文** 保留，不会执行也不会被静默删除。
