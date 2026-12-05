# 报告与只读视图

除了查询和编辑，MDDB 还可以把一份 Markdown 的全部数据交给你自己写的 HTML 模板，用来生成静态报告或本机只读实时视图。

## 模板约定

模板中必须 **恰好有一个闭合的** 数据占位：

```html
<script id="mddb-data" type="application/json"></script>
```

MDDB 会把文档的完整命名空间（`meta`、`sections`、`objects`、`tables`、`lists`）以转义后的 JSON 填入这个位置。模板自己的脚本读取它并负责展示：

```html
<script>
  const data = JSON.parse(document.getElementById('mddb-data').textContent)
  console.log(data.tables.tasks.rows)
</script>
```

想先看一下数据结构，可以运行 `mddb dump FILE`。

::: warning 模板是受信任的本机代码
模板中的脚本会在你的浏览器中运行。只使用你自己编写或信任的模板。
:::

## 生成静态报告

```sh
mddb render notebook.md --template report.html -o out.html
```

- 生成的文件内嵌 **一次快照** 的数据，之后修改 Markdown 不会影响它。
- 导出拒绝覆盖源文件或模板（包括硬链接别名）。

## 本机只读实时视图

```sh
mddb serve notebook.md --template report.html --port 8765
```

- 默认监听 `127.0.0.1:8765`；页面通过 `GET /api/data` 每次重新读取文件。
- 这个服务是只读的：写请求会返回 HTTP 405。
- `--host` 可以改变监听地址；除非你清楚后果，请保持回环地址。

[示例](/examples/) 中的项目进度板和费用报告就是这种模板的实际例子。
