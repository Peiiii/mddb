export const aiOnboardingPrompt = `请帮我接入并使用 MDDB：它把普通 Markdown 作为唯一数据源，支持列表、待办、表格的结构化管理，并附带 Agent Skill。

先自行读取这些权威入口，不需要让我先阅读文档：
- AI 索引：https://mddb.peiiii.com/llms.txt
- Skill 原文：https://mddb.peiiii.com/skills/mddb/SKILL.md
- 环境与接入说明：https://mddb.peiiii.com/guide/ai-access

请检查当前运行环境，按文档安装稳定版 @peiiii/mddb，并用 mddb skill install --target .agents/skills 接入当前项目；如果你的工具有专用的 Skill 目录，使用它实际支持的位置。已有修改过的 Skill 不要覆盖。完成后验证 mddb --version、Skill 文件和一次非写入读取。无法执行安装或访问本机文件时，说明具体缺少的能力。

我随后会告诉你需要管理的文件和操作。请在我的授权范围内完成；没有具体任务时只完成接入，不自行修改我的文档。列表/待办使用条目动作，表格使用记录/字段动作；修改前先读取和预览，保存后回查，冲突时重新读取。不要把本机服务暴露到公网。

如果我只是想在线体验，打开 https://mddb.peiiii.com/demos/workspace/ 。在线演示的数据只在当前浏览器；需要处理该数据时使用浏览器界面，或让我导出 Markdown 后在本机操作，不要假设本站提供公开写入 API。`
