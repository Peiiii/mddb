# 本机 Agent 资源 API

默认基址 `http://127.0.0.1:8772`。仅绑定回环，不做公网分享。每个列表、待办列表、表格可登记成一个稳定资源，独立页面与 API 使用同一个32位ID。

## 发现与登记

1. `GET /api/files`：文档名称。
2. `GET /api/document?name=文档.md`：文档快照与 `revision`。
3. `POST /api/resources`：`{"file":"文档.md","revision":"当前SHA-256"}` 一次登记文档中的所有可管理集合；可额外传 `block:"bN"` 只登记一个。返回更新后的文档与 `resources`。
4. `GET /api/resources`：所有已登记资源，含 `id`、`file`、`kind`、`page_url`、`api_url`。

新建集合块直接携带ID；既有/导入文档按上述入口显式登记。首次登记是显式写操作，会在 Markdown 中增加 `<!-- mddb:block id=… -->`；重复登记幂等。普通 GET 不改文件。新建空集合用 `mddb:empty-list` 注释保存空集合状态。重排前方内容、重启或移动/重命名文档不改变ID；移动集合时须连同其前面的ID标记一起移动。复制文件的重复ID会明确报错。

## 单资源读写

- 页面：`/?resource=ID`，只展示并管理当前集合。
- `GET /api/resources/ID`：`revision`、当前块的 `document.blocks[0]`、当前块原文与资源地址；不返回其它块。
- `POST /api/resources/ID`：结构化动作及最新 `revision`，成功返回新快照与 diff。
- `POST /api/resources/ID/preview`：相同负载，只返回 diff，不写文件。
- `GET /api/resources/ID/prompt`：只读生成当前资源的 AI 修改提示词，返回 `prompt`、`kind`、`resource_id`。包含本机页面/API 地址、对应类型的动作、版本冲突和预览约定，不嵌入易过期的 revision 或条目索引。界面点击“AI 修改提示词”先打开预览，随后点击“一键复制”；打开预览不会自动写剪贴板。尚未登记的集合会先显式登记稳定 ID。

所有 POST 使用 `Content-Type: application/json`。Agent 可省略 Origin；浏览器 Origin 必须同源。单资源接口不接受 `file`、`block`、任意 SQL 或路径字段。

列表与待办只操作条目，明细/备忘卡片是展示方式，不引入表格字段。

| action | 附加字段 | 用途 |
| --- | --- | --- |
| item_add | title, body, done | 新增条目，body 可空，done 为 null/false/true |
| item_set | index, title, body, done | 修改零基索引条目 |
| item_delete | index | 删除条目，删空后仍可通过同一地址新增 |
| toggle | index, done | 切换既有待办，done 必须布尔 |

表格独立操作字段与记录，不能调用列表动作；列表也不能调用下列动作。

| action | 附加字段 | 用途 |
| --- | --- | --- |
| row_add | values | 向表格新增完整一行 |
| row_set | index, values | 修改表格行 |
| row_delete | index | 删除表格行 |
| column_add | name | 新增字段 |

两种资源都可用 `edit(content)` 替换当前块的 Markdown 以恢复/撤销；不能跨列表/表格类型转换。AI 提示词只提供该类型的结构化动作，不推荐整块重写。

条目标题单行1–300字符，正文最多20000字符，支持多行段落；嵌套列表暂不支持。done=null 是普通条目/备忘录，false/true 是待办。表格 values 按列顺序传完整标量数组，空字符串映射 NULL，现有 schema/主键照常校验。

例：先 GET 资源，再新增一条备忘录：

```python
import json
from urllib.request import Request, urlopen
api = 'http://127.0.0.1:8772/api/resources/替换为真实ID'
with urlopen(api) as r:
    current = json.load(r)
payload = {'action': 'item_add', 'revision': current['revision'],
           'title': '项目复盘', 'body': '已经验证的结果。\n下一步要核对的证据。', 'done': None}
request = Request(api, data=json.dumps(payload).encode('utf-8'),
                  headers={'Content-Type': 'application/json'})
with urlopen(request) as r:
    saved = json.load(r)
```

revision 是整份源文件的 SHA-256。其它块改动也会让旧版本失效；409 时必须重读并重新判断，不自动重放。索引仅在所读版本下有效。不存在资源404，无效操作422，跨源403，媒体类型415。写入沿同一快照经过冲突检查与原子替换。页面删除可即时撤销，Agent 可保存修改前块原文，再在新的 revision 下使用 edit 恢复。
