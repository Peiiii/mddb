# 费用报告

<a class="demo-launch" href="/demos/expense-report/" target="_self">直接在线体验 →</a>


一个虚构小团队的月度费用记录：金额是显式的 `real` 类型，是否报销是 `bool` 类型，预算放在 JSON 对象里。页面按类别汇总，并筛选待报销事项。

- 数据：[`examples/expense-report/expenses.md`](https://github.com/Peiiii/mddb/blob/main/examples/expense-report/expenses.md)
- 页面模板：[`examples/expense-report/index.html`](https://github.com/Peiiii/mddb/blob/main/examples/expense-report/index.html)（只读实时视图，运行在 `http://127.0.0.1:8771`）

## 数据文件

<<< ../../../examples/expense-report/expenses.md{md}

## 查看类型

```sh
mddb tables expenses.md
```

```text
name      source  rows  columns
expenses  anchor  6     id:INTEGER, date:TEXT, category:TEXT, item:TEXT, amount:REAL, reimbursed:BOOLEAN
```

## 分类汇总

```sh
mddb query expenses.md "SELECT category, round(sum(amount), 2) AS total FROM expenses GROUP BY category ORDER BY total DESC" --format json
```

```json
[{"category": "软件订阅", "total": 1300.0}, {"category": "基础设施", "total": 808.5}, {"category": "办公", "total": 249.0}, {"category": "差旅", "total": 168.0}]
```

## 待报销事项

布尔列在 SQL 中可以与 `0` / `1` 比较：

```sh
mddb query expenses.md "SELECT id, item, amount FROM expenses WHERE reimbursed = 0"
```

```text
id  item          amount
3   显示器支架      249.0
4   AI 开发工具     980.0
6   客户走访交通    168.0
```

## 读取预算与属性

```sh
mddb get expenses.md objects.budget.limit --format json   # 5000
mddb get expenses.md meta.period                          # 2026 年 12 月
```

## 修改

标记第 3 笔已报销，先预览：

```sh
mddb exec expenses.md "UPDATE expenses SET reimbursed = 1 WHERE id = 3" --dry-run
```

确认差异后去掉 `--dry-run` 保存，并用 `query` 回查。
