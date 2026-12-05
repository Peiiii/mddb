# 本机资源 API

资源 API 由 `mddb workspace` 提供，**只运行在你自己的电脑上**，默认基址 `http://127.0.0.1:8772`。本文档网站不提供、也不代理这个 API。

## 端点速览

| 方法与路径 | 作用 | 是否写文件 |
| --- | --- | --- |
| `GET /api/files` | 列出工作空间文档名称 | 否 |
| `GET /api/document?name=文档.md` | 文档快照与 `revision` | 否 |
| `POST /api/resources` | 登记文档中的集合，获得稳定 ID | **是**（写入 ID 标记） |
| `GET /api/resources` | 列出所有已登记资源 | 否 |
| `GET /api/resources/ID` | 读取单个资源及最新 `revision` | 否 |
| `POST /api/resources/ID/preview` | 预览动作，只返回 diff | 否 |
| `POST /api/resources/ID` | 保存动作，返回新快照、新 `revision` 与 diff | **是** |
| `GET /api/resources/ID/prompt` | 生成该资源的 AI 修改提示词 | 否 |
| `/?resource=ID` | 浏览器中的独立资源页面 | — |

## 规范原文

以下内容直接引用自仓库 [`docs/resource-api.md`](https://github.com/Peiiii/mddb/blob/main/docs/resource-api.md)，是资源 API 的权威约定。

<div class="canonical">

<!--@include: ../../../docs/resource-api.md{3,}-->

</div>

## 完整流程示例（curl）

下面以一个待办列表资源为例，演示“读取—预览—确认—保存—回查”。先在工作空间中点击集合的 **地址 / API** 获得真实 ID，或者通过 `GET /api/resources` 查找。脚本只用 `curl` 和 MDDB 本身已要求的 `python3`。

要点：

- **只读取一次**：响应保存为 `snapshot.json`，展示的条目、你选择的索引和请求中的 `revision` 都来自这同一份快照。即使在你阅读期间有人重排了条目，旧索引也只会和旧 `revision` 配对，服务端以 409 拒绝，而不会改错条目。
- **同一个 BODY**：预览和保存发送逐字节相同的负载。
- **错误可见并立即停止**：任何非 2xx 响应都会打印状态码和服务端错误正文，脚本随即退出，不会继续执行后续步骤。

把下面内容保存为 `toggle-task.sh`，填入真实 ID，然后在一个空的临时目录中运行 `bash toggle-task.sh`（脚本会在当前目录写入 `snapshot.json`、`response.json`）：

```sh
#!/usr/bin/env bash
set -eu
API=http://127.0.0.1:8772/api/resources/替换为真实ID

# 非 2xx 时打印状态码与错误正文并返回失败；set -e 会让脚本就此停止
call() {
  status=$(curl -sS -o response.json -w '%{http_code}' "$@")
  if [ "$status" -ge 300 ]; then echo "HTTP $status: $(cat response.json)" >&2; return 1; fi
}

# 1. 读取一次，保存快照；从这份快照中查看类型、revision 和条目索引
call "$API"
mv response.json snapshot.json
python3 -c 'import json; s = json.load(open("snapshot.json")); b = s["document"]["blocks"][0]
print("kind:", b["kind"], " revision:", s["revision"])
for i, item in enumerate(b["items"]): print(i, item["done"], item["text"])'

# 2. 从同一份快照中选择索引并构造负载
read -r -p "要勾选为已完成的条目索引: " INDEX
BODY=$(python3 -c 'import json, sys; s = json.load(open("snapshot.json"))
print(json.dumps({"action": "toggle", "revision": s["revision"], "index": int(sys.argv[1]), "done": True}))' "$INDEX")

# 3. 预览：只返回 diff，不写文件
call -X POST "$API/preview" -H 'Content-Type: application/json' --data-binary "$BODY"
python3 -c 'import json; print(json.load(open("response.json"))["diff"])'

# 4. 确认后保存：发送完全相同的 BODY
read -r -p "差异是否符合预期？输入 y 保存: " ANSWER
[ "$ANSWER" = y ] || { echo "未保存。"; exit 0; }
call -X POST "$API" -H 'Content-Type: application/json' --data-binary "$BODY"
python3 -c 'import json; r = json.load(open("response.json")); print("new revision:", r["revision"])'

# 5. 回查
call "$API"
python3 -c 'import json, sys; print(json.load(open("response.json"))["document"]["blocks"][0]["items"][int(sys.argv[1])])' "$INDEX"
```

若脚本打印 `HTTP 409: …` 并停止，说明文件在快照之后变化了：重新运行脚本，从新的快照重新判断。**不要** 只替换 `revision` 后重发旧的 `BODY`（旧索引可能已指向别的条目）。

表格资源使用 `row_add`、`row_set`、`row_delete`、`column_add`，例如：

```json
{"action": "row_set", "revision": "最新的revision", "index": 0, "values": [1, "Review", "DONE"]}
```

`values` 必须按当前 `columns` 顺序给出完整的一行。

## 状态码

| 状态码 | 含义 | 应对 |
| --- | --- | --- |
| 200 | 成功 | 保存后使用返回的新 `revision` |
| 403 | 浏览器跨源写入 | 从同源页面或不带 Origin 的本机客户端发起 |
| 404 | 资源不存在 | 重新 `GET /api/resources` 确认 ID |
| 409 | `revision` 已过期（整份文件有任何变化） | 重新 GET 并重新判断，不自动重放 |
| 415 | 不是 `application/json` | 设置 `Content-Type: application/json` |
| 422 | 输入无效（字段不匹配、索引越界、类型不符、跨类型动作等） | 修正请求，不要改用更宽的写接口绕过 |

更多背景见 [预览、保存与版本冲突](/guide/safe-writes) 与 [列表、待办与表格](/guide/lists-and-tables)。
