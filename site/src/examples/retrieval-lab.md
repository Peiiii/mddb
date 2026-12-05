# 检索回归实验室

<a class="demo-launch" href="/demos/retrieval-lab/" target="_self">直接在线体验 →</a>


一个模拟的检索系统回归评测：比较“稳定版”和“候选版”在 16 个用例上的得分与延迟，按验收阈值判断能否发布。**分数和延迟都是合成的固定数据**，并没有运行真实的检索系统。

这个示例的重点是：在通用引擎之上，构建一个 **只开放有限动作** 的可写本机应用。

- 数据：[`examples/retrieval-lab/evaluation.md`](https://github.com/Peiiii/mddb/blob/main/examples/retrieval-lab/evaluation.md)
- 应用服务：[`examples/retrieval-lab/serve.py`](https://github.com/Peiiii/mddb/blob/main/examples/retrieval-lab/serve.py)
- 页面：[`examples/retrieval-lab/index.html`](https://github.com/Peiiii/mddb/blob/main/examples/retrieval-lab/index.html)（运行在 `http://127.0.0.1:8769`）

## 数据文件

<<< ../../../examples/retrieval-lab/evaluation.md{md}

## 用 CLI 分析

按类别比较候选版和基线的平均分：

```sh
mddb query evaluation.md "SELECT category, count(*) AS cases, round(avg(score),1) AS candidate, round(avg(baseline_score),1) AS baseline FROM cases GROUP BY category"
```

```text
category  cases  candidate  baseline
权限边界   4      83.8       78.0
精确命中   4      95.8       91.8
语义召回   4      87.3       69.3
跨文档     4      76.3       67.3
```

找出还没有候选版结果的用例（空单元格就是 `NULL`）：

```sh
mddb query evaluation.md "SELECT id, question FROM cases WHERE score IS NULL" --format json
```

```json
[{"id": 12, "question": "开启加密后如何确认备份可恢复？"}]
```

读取验收阈值：

```sh
mddb get evaluation.md objects.gates --format json
```

```json
{"min_score": 75, "pass_rate": 85, "p95_ms": 340}
```

## 应用只开放四种动作

`serve.py` 不暴露任意 SQL 或整份文件写入，只接受四种带校验的 JSON 动作，并且每个动作都必须携带最新的 `revision`：

| action | 字段 | 作用 |
| --- | --- | --- |
| `case` | `id`、`score`、`ms` | 写入一个用例的候选版得分（0–100）与延迟（1–10000 ms） |
| `gates` | `min_score`、`pass_rate`、`p95_ms` | 修改验收阈值 |
| `check` | `index`、`done` | 勾选或取消签核清单中的一项 |
| `review` | `summary` | 更新评审结论段落（1–500 字符） |

页面先调用 `POST /api/preview` 展示差异，确认后调用 `POST /api/save`，由引擎检查版本并原子替换文件。文件在此期间被修改会返回 409，页面提示重新读取。服务拒绝绑定非回环地址。

同样的修改也可以用 CLI 预览：

```sh
mddb exec evaluation.md "UPDATE cases SET score=81, ms=301 WHERE id=12" --dry-run
mddb set evaluation.md objects.gates.p95_ms 320 --json --dry-run
```

单独运行这个应用（在仓库根目录）：

```sh
python3 examples/retrieval-lab/serve.py --file /path/to/copy-of-evaluation.md
```

不加 `--file` 时会直接修改仓库中的示例文件，建议先复制一份。
