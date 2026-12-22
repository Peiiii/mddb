# MDDB

**一份人可以直接编辑、Agent 可以结构化读写的 Markdown 数据库。**

Markdown 是唯一持久来源。表格在每次操作时投影到内存 SQLite，修改局部写回源文件；标题、正文、元数据、对象和清单可以共存。配套本机工作空间、资源 API 和 Agent Skill。

**文档网站：<https://mddb.peiiii.com>**

[English](README.md) · [CLI 与格式](docs/cli.md) · [资源 API](docs/resource-api.md) · [Skill](skills/mddb/SKILL.md)

## 安装

需要 macOS/Linux、Python 3.10+。npm 入口另需 Node.js 18+；npm 不会替你安装 Python。Windows 可使用 WSL，首版不支持原生 Windows。

```sh
npm install -g @peiiii/mddb
# 或 Python 独立应用安装：
pipx install 'git+https://github.com/Peiiii/mddb.git#v0.1.0'

mddb --version
mddb init notebook.md
mddb query notebook.md 'SELECT * FROM tasks' --format json
mddb exec notebook.md "UPDATE tasks SET status='DONE' WHERE id=1" --dry-run
mddb exec notebook.md "UPDATE tasks SET status='DONE' WHERE id=1"
mddb query notebook.md 'SELECT status FROM tasks WHERE id=1' --format json
```

版本化 wheel 和 npm 压缩包见 [GitHub Releases](https://github.com/Peiiii/mddb/releases)。npm 包名为 `@peiiii/mddb`，Python 分发名为 `mddb-agent`；正式版使用 npm 默认的 `latest` 通道；Python wheel 从 GitHub Releases 下载，尚未发布到 PyPI。

## 安装 Skill 与打开界面

[MDDB Skill](skills/mddb/SKILL.md) 随 npm 包和 Python wheel 分发。只需安装一次，数据操作和自定义视图共用同一个入口。

**版本提示**　v0.1.0 只含数据 Skill。要提前使用视图开发功能，可在新环境运行 `pipx install 'git+https://github.com/Peiiii/mddb.git@main'`。用 `mddb views --help` 查看当前版本随包提供的内容。

```sh
mddb skill install --target .agents/skills
mddb workspace --directory ./notes --seed --port 8772
```

将 `.agents/skills` 换成目标工具读取的目录即可。若工具无法自动发现，运行 `mddb skill path`，让 AI 读取返回目录中的 `SKILL.md`。升级 MDDB 不会同步已复制的文件。更新时可先装到临时目录，对比后合并本地改动。

Skill 安装到明确指定的项目目录，拒绝覆盖不同内容的已有 Skill。可以对 Agent 说：“使用 MDDB 修改 notebook.md 中任务 1 的状态，先预览，再保存并回查。”

工作空间支持文档导入/新建、文本块、结构化列表/待办、表格、独立资源地址及 API。列表管理条目，表格管理字段和记录；列表的明细或卡片展示不会改变底层类型。“AI 修改提示词”先弹出完整预览，再提供“一键复制”。未知语法只读保留。`--seed` 仅补入缺失样例，已有文档不覆盖。

## 当前边界

面向单文件、小数据量、低并发本机场景。写入有差异预览、哈希/inode 冲突检查、锁与原子替换；不遵守锁的外部编辑器仍可能在最终核验与替换之间竞争。不提供跨文件事务、多人账号、网络共享或完整 CommonMark 富文本编辑。服务仅监听回环，重要文件建议保留 Git 历史。

本项目独立于 npm 上已有的无作用域 `mddb` 包。运行时仅依赖 Python 标准库；示例均为合成数据。验证、贡献方式见 [English README](README.md) 与 [CONTRIBUTING](CONTRIBUTING.md)，许可证为 [MIT](LICENSE)。

## 后续发版

维护者更新 Python/npm 版本后推送对应 `v<版本>` 标签即可。GitHub Actions 先验证、构建和安装，再通过 OIDC 发布 npm、匿名重装回查并生成 GitHub Release。正常发版不需要再次登录 npm，也不保存个人发布 token。首次受信任配置限定为本仓库、`publish.yml` 工作流及仅允许版本标签的 `npm-publish` 环境。

### 可组合视图（源码版）

在仓库根目录执行 `python3 -m mddb serve examples/attention/studio.md --view attention` 打开本机专注页和复盘页。通过 [契约与绑定](docs/designs/composable-views.md)接入不同文档，或用 [CLI](docs/cli.md#composable-read-only-views) 切换独立简报模板。

[视图开发指南](skills/mddb/references/views.md)。[创建、发现、验收和切换命令](docs/cli.md#view-development)。
