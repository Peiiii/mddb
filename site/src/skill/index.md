# Agent Skill 原文

MDDB 自带的 Agent Skill 位于仓库 [`skills/mddb`](https://github.com/Peiiii/mddb/tree/main/skills/mddb)，同时打包进 npm 包和 Python wheel。用 `mddb skill install --target .agents/skills` 安装到项目中，或用 `mddb skill path` 查看安装包内的位置。中文使用说明见 [Agent 与 Skill](/guide/agent)。

Skill 由两个文件组成：

- `SKILL.md`：何时选择 CLI、何时选择资源 API，如何预览、保存、回查，以及冲突与授权边界。
- `references/resources.md`：本机块资源的动作与冲突处理，见 [Skill 资源参考](/skill/references/resources)。

以下是 `SKILL.md` 正文（英文原文，随仓库更新）。Agent 读取的就是这份内容。

<div class="canonical">

<!--@include: ../../../skills/mddb/SKILL.md{8,}-->

</div>
