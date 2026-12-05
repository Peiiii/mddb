/**
 * Raw files for AI agents, generated into the build output from canonical
 * repository files (never edited copies):
 *
 *   /skills/mddb/**        the bundled Agent Skill, byte-identical
 *   /docs/cli.md           CLI and Markdown contract, byte-identical
 *   /docs/resource-api.md  local resource API contract, byte-identical
 *   /llms.txt              index of the above (https://llmstxt.org format)
 *
 * Used by the VitePress buildEnd hook (config.mts) and by the required AI
 * access gate in scripts/check-site.mjs.
 */
import { copyFileSync, mkdirSync, readdirSync, statSync, writeFileSync } from 'node:fs'
import { dirname, join, relative, resolve, sep } from 'node:path'
import { fileURLToPath } from 'node:url'

export const SITE_URL = 'https://mddb.peiiii.com'
export const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..')

const walk = (dir) =>
  readdirSync(dir).flatMap((name) => {
    const path = join(dir, name)
    return statSync(path).isDirectory() ? walk(path) : [path]
  })

/** [repository-relative source, site path] for every raw file. */
export function aiFiles() {
  const skill = walk(join(REPO_ROOT, 'skills', 'mddb'))
    .map((file) => relative(REPO_ROOT, file).split(sep).join('/'))
    .sort()
  return [...skill, 'docs/cli.md', 'docs/resource-api.md'].map((source) => [source, '/' + source])
}

const describe = {
  'skills/mddb/SKILL.md': 'Agent Skill entry point: choosing CLI or local resource API, preview/save/read-back, list versus table semantics, conflict and authorization rules (English).',
  'skills/mddb/references/resources.md': 'Skill reference for local block resources: actions, revision conflicts, registration (English).',
  'skills/mddb/agents/openai.yaml': 'Skill display metadata for agents that read agents/openai.yaml.',
  'docs/cli.md': 'CLI and Markdown contract: commands, table markers, types, namespaces, HTML snapshots (English).',
  'docs/resource-api.md': 'Local resource API contract: discovery, registration, per-resource actions, preview, revision and status codes (Chinese).'
}

export function llmsTxt() {
  const link = (path, title, note) => `- [${title}](${SITE_URL}${path})${note ? `: ${note}` : ''}`
  const raw = Object.fromEntries(aiFiles())
  const skill = aiFiles().filter(([source]) => source.startsWith('skills/'))
  return `# MDDB

> MDDB is a Markdown database that people edit directly and agents read and write structurally. The Markdown file is the only persistent source: tables are projected into in-memory SQLite per operation and edits are written back narrowly. It ships a CLI, a local block workspace with a revision-bound resource API, and an Agent Skill.

Facts for agents:

- Install with \`npm install -g @peiiii/mddb\` (or \`pipx install 'git+https://github.com/Peiiii/mddb.git#v0.1.0'\`). Requires macOS or Linux with Python 3.10+; the npm launcher also needs Node.js 18+. Native Windows is not supported (use WSL). MDDB is not published on PyPI.
- Prefer \`mddb skill install --target .agents/skills\`: it installs the Skill matching the installed MDDB version and refuses to overwrite a modified copy. The raw Skill files below track the latest documentation.
- The workspace and resource API run only on the user's own machine (default http://127.0.0.1:8772, loopback only). This site never hosts, proxies or receives them. Never expose the local service to the network to reach it.
- Every write: read, preview (\`--dry-run\` or \`POST …/preview\`), save, read back. Resource writes carry the latest \`revision\`; on HTTP 409 reread and reassess, never replay. Lists/tasks take item actions; tables take row/column actions; never mix them.

## Agent Skill

${skill.map(([source, path]) => link(path, source.replace('skills/mddb/', ''), describe[source])).join('\n')}

## Contracts

${link(raw['docs/cli.md'], 'CLI and Markdown contract', describe['docs/cli.md'])}
${link(raw['docs/resource-api.md'], 'Local resource API', describe['docs/resource-api.md'])}

## Documentation (Chinese)

${link('/guide/ai-access', 'AI 访问、Skill 安装与本机 API 安全使用', 'how agents discover these files, install the Skill and use the local API safely')}
${link('/guide/quickstart', '快速开始', 'install, init, query, preview, save, read back')}
${link('/guide/agent', 'Agent 与 Skill', 'when to use the CLI versus the resource API')}
${link('/guide/safe-writes', '预览、保存与版本冲突', 'revision binding and HTTP 409 handling')}
${link('/guide/lists-and-tables', '列表、待办与表格', 'entry versus record semantics')}

## Optional

- [Source repository](https://github.com/Peiiii/mddb): code, issues and releases
- [npm package @peiiii/mddb](https://www.npmjs.com/package/@peiiii/mddb)
`
}

/** Write raw files and llms.txt into a built site directory. */
export function writeAiFiles(outDir) {
  for (const [source, path] of aiFiles()) {
    const target = join(outDir, ...path.split('/').filter(Boolean))
    mkdirSync(dirname(target), { recursive: true })
    copyFileSync(join(REPO_ROOT, source), target)
  }
  writeFileSync(join(outDir, 'llms.txt'), llmsTxt())
}
