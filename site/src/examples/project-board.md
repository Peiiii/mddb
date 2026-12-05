# 项目进度板

<a class="demo-launch" href="/demos/project-board/" target="_self">直接在线体验 →</a>


一个虚构的“Aurora 发布计划”项目看板：任务表通过 `owner_id` 关联负责人表，页面按状态分组展示，并带有发布清单。

- 数据：[`examples/project-board/project.md`](https://github.com/Peiiii/mddb/blob/main/examples/project-board/project.md)
- 页面模板：[`examples/project-board/index.html`](https://github.com/Peiiii/mddb/blob/main/examples/project-board/index.html)（只读实时视图，运行在 `http://127.0.0.1:8770`）

## 数据文件

<<< ../../../examples/project-board/project.md{md}

文件里有 Frontmatter、命名段落 `summary`、两张带主键和类型的表格 `tasks` / `owners`，以及命名清单 `release`。

## 发现结构

```sh
mddb inspect project.md
```

```text
path              kind     detail
meta.title        meta     str
meta.owner        meta     str
meta.cycle        meta     str
meta.status       meta     str
sections.summary  section  1 lines
tables.tasks      table    6 rows, 6 columns
tables.owners     table    3 rows, 3 columns
lists.release     list     1/3
```

## 跨表查询

未完成的任务及其负责人：

```sh
mddb query project.md "SELECT t.id, t.title, o.name AS owner, t.status FROM tasks t JOIN owners o ON o.id = t.owner_id WHERE t.status != 'DONE' ORDER BY t.priority, t.id"
```

```text
id  title             owner  status
2   数据导入与错误恢复  阿川    DOING
3   API 限流问题定位    阿川    BLOCKED
4   搜索结果交互验收    小林    TODO
5   发布说明与迁移指南  明月    TODO
```

按状态统计故事点，并输出为 Markdown 表格：

```sh
mddb query project.md "SELECT status, count(*) AS tasks, sum(points) AS points FROM tasks GROUP BY status ORDER BY points DESC" --format md
```

```markdown
| status | tasks | points |
| --- | --- | --- |
| DONE | 2 | 8 |
| DOING | 1 | 8 |
| TODO | 2 | 5 |
| BLOCKED | 1 | 5 |
```

## 修改：先预览

把被阻塞的任务 3 改回进行中：

```sh
mddb exec project.md "UPDATE tasks SET status='DOING' WHERE id=3" --dry-run
```

差异只涉及 `tasks` 表（该表被重新对齐排版），`owners` 表、段落和清单都不变。确认后去掉 `--dry-run` 保存，再用 `query` 回查。

勾选发布清单中的一项：

```sh
mddb list check project.md release '内测回归通过' --dry-run
```

```diff
 <!-- mddb:list name=release -->
 - [x] 范围冻结
-- [ ] 内测回归通过
+- [x] 内测回归通过
 - [ ] 发布说明就绪
```
