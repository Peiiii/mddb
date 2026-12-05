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

下面以一个待办列表资源为例，演示“读取—预览—保存—回查”。先在工作空间中点击集合的 **地址 / API** 获得真实 ID，或者通过 `GET /api/resources` 查找。示例使用 `jq` 提取字段。

```sh
API=http://127.0.0.1:8772/api/resources/替换为真实ID

# 1. 读取：核对类型，记下 revision 和要修改的条目索引
curl -s "$API" | jq '{kind: .document.blocks[0].kind, revision, items: .document.blocks[0].items}'
REV=$(curl -s "$API" | jq -r .revision)

# 2. 预览：只返回 diff，不写文件
BODY=$(jq -n --arg rev "$REV" '{action:"toggle", revision:$rev, index:0, done:true}')
curl -s -X POST "$API/preview" -H 'Content-Type: application/json' -d "$BODY" | jq -r .diff

# 3. 保存：发送完全相同的负载
curl -s -X POST "$API" -H 'Content-Type: application/json' -d "$BODY" | jq '{revision, diff}'

# 4. 回查
curl -s "$API" | jq '.document.blocks[0].items[0]'
```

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
