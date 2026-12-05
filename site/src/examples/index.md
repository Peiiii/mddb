# 示例概览

<a class="demo-launch" href="/demos/workspace/" target="_self">打开完整可编辑工作空间 →</a>

直接体验文档创建和导入、managed 列表、待办增删改、多视图表格、预览保存、撤销与 Markdown 导出。这里复用本机工作空间的界面和真实 Python 引擎；数据只保存在当前浏览器，刷新后仍在。下面三个案例用于补充展示报告与特定流程。

仓库的 [`examples/`](https://github.com/Peiiii/mddb/tree/main/examples) 目录包含三个小应用。它们展示同一个思路：**一份 Markdown 文件同时是数据源、可查询的数据库和应用的后端**。所有数据都是 **合成的演示数据**。

| 示例 | 展示什么 | 数据文件 |
| --- | --- | --- |
| [项目进度板](/examples/project-board) | 任务与负责人 JOIN、看板分组、筛选、发布清单 | `examples/project-board/project.md` |
| [费用报告](/examples/expense-report) | 显式类型的金额与布尔、预算对象、分类汇总、报销筛选 | `examples/expense-report/expenses.md` |
| [检索回归实验室](/examples/retrieval-lab) | 有限动作的写回应用：预览差异、原子保存、签核与发布门槛 | `examples/retrieval-lab/evaluation.md` |

## 直接在线体验

无需安装或登录，每个 Demo 都有独立地址，可以直接分享。

| 在线 Demo | 可以体验 |
| --- | --- |
| <a class="demo-launch" href="/demos/project-board/" target="_self">打开项目进度板 →</a> | 搜索任务、按负责人筛选、状态看板与发布清单 |
| <a class="demo-launch" href="/demos/expense-report/" target="_self">打开费用报告 →</a> | 费用类别与报销状态筛选、金额汇总、预算与明细联动 |
| <a class="demo-launch" href="/demos/retrieval-lab/" target="_self">打开检索实验室 →</a> | 编辑复验分数、调整阈值、预览修改、保存与刷新回读、签核、恢复示例 |

项目看板和费用报告由真实 MDDB 引擎在构建时读取 Markdown 生成，提供交互式浏览。检索实验室采用有限动作的浏览器沙盒：每位访客的修改保存在自己的浏览器，不上传服务器，不影响别人；刷新后仍可继续。三页都支持下载 Markdown，供本机 MDDB 使用。

浏览器沙盒演示不运行 Python/SQLite，也不提供公开的资源 API；完整 SQL、文件锁、原子写回和 Agent API 请使用本机 MDDB。清除浏览器站点数据会清除沙盒存档，重要修改请先下载。

## 运行全部示例

需要克隆仓库，在 macOS/Linux 上用 Python 3.10+ 运行：

```sh
git clone https://github.com/Peiiii/mddb.git
cd mddb
python3 examples/serve.py
```

| 地址 | 内容 |
| --- | --- |
| `http://127.0.0.1:8768/examples` | 示例目录页 |
| `http://127.0.0.1:8769` | 检索回归实验室 |
| `http://127.0.0.1:8770` | 项目进度板 |
| `http://127.0.0.1:8771` | 费用报告 |
| `http://127.0.0.1:8772` | 通用工作空间（带示例文档） |

这个开发启动器会把示例数据复制到仓库中被 Git 忽略的 `.local/` 目录再运行，**不会修改仓库中的示例文件**。所有服务都只监听本机回环地址。

## 不克隆仓库

只安装了 MDDB 的用户，可以直接打开带示例文档的工作空间：

```sh
mddb workspace --directory ./notes --seed
```

也可以把下面各页中的数据文件内容保存为本地 `.md` 文件，直接用 `mddb query` 体验查询。

## 仓库说明原文

以下内容引用自 [`examples/README.md`](https://github.com/Peiiii/mddb/blob/main/examples/README.md)：

<div class="canonical">

<!--@include: ../../../examples/README.md{3,}-->

</div>
