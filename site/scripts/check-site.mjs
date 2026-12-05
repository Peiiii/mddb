#!/usr/bin/env node
// Post-build checks for the MDDB documentation site. Run after `npm run build`.
//
// - every expected page and the 404 page exist;
// - internal links and #anchors resolve inside the built site;
// - content included from canonical repository files actually rendered;
// - every CLI command/flag in mddb/cli.py and every resource action in
//   mddb/workspace.py is documented (drift guard);
// - the Chinese search index finds real pages for real queries;
// - no private paths, emails or credential-like strings were published.
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs'
import { dirname, join, relative, resolve, sep } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import MiniSearch from 'minisearch'
import { searchOptions, tokenize } from '../.vitepress/search-tokenize.mjs'
import { SITE_URL, aiFiles, llmsTxt } from '../.vitepress/ai-files.mjs'

const site = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const repo = resolve(site, '..')
const dist = join(site, '.vitepress', 'dist')
const failures = []
const fail = (message) => failures.push(message)
let checks = 0
const check = (ok, message) => {
  checks++
  if (!ok) fail(message)
}

if (!existsSync(dist)) {
  console.error('Build output missing: run `npm run build` first.')
  process.exit(1)
}

const walk = (dir) =>
  readdirSync(dir).flatMap((name) => {
    const path = join(dir, name)
    return statSync(path).isDirectory() ? walk(path) : [path]
  })
const files = walk(dist)
const htmlFiles = files.filter((f) => f.endsWith('.html'))
const read = (path) => readFileSync(path, 'utf8')
const pagePath = (route) => join(dist, route === '/' ? 'index.html' : route.endsWith('/') ? `${route}index.html` : `${route}.html`)

const decode = (s) =>
  s
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;|&#x27;/g, "'")
    .replace(/&amp;/g, '&')
const text = (html) => decode(html.replace(/<script[\s\S]*?<\/script>/g, '').replace(/<[^>]+>/g, ''))
// Only the article body, so the sidebar or search data cannot satisfy a check.
const body = (route) => {
  const html = read(pagePath(route))
  const start = html.indexOf('<main')
  const end = html.indexOf('</main>')
  return start >= 0 && end > start ? html.slice(start, end) : html
}

// 1. Pages ------------------------------------------------------------------
const routes = [
  '/',
  '/guide/introduction',
  '/guide/installation',
  '/guide/quickstart',
  '/guide/workspace',
  '/guide/lists-and-tables',
  '/guide/markdown-format',
  '/guide/reports',
  '/guide/agent',
  '/guide/safe-writes',
  '/guide/faq',
  '/guide/ai-access',
  '/reference/cli',
  '/reference/resource-api',
  '/skill/',
  '/skill/references/resources',
  '/examples/',
  '/examples/project-board',
  '/examples/expense-report',
  '/examples/retrieval-lab'
]
for (const route of routes) check(existsSync(pagePath(route)), `missing page ${route}`)
const notFound = join(dist, '404.html')
check(existsSync(notFound) && read(notFound).includes('页面不存在'), '404.html missing or not localized')
check(existsSync(join(dist, '_headers')), '_headers missing from build output')
check(existsSync(join(dist, 'sitemap.xml')), 'sitemap.xml missing')
for (const route of routes) {
  const html = read(pagePath(route))
  check(html.includes('<html lang="zh-CN"'), `${route}: not marked zh-CN`)
  check(html.includes('name="viewport"'), `${route}: missing mobile viewport`)
  check(html.includes('class="VPNavBarHamburger'), `${route}: missing mobile navigation toggle`)
  const blocks = (html.match(/<div class="language-/g) ?? []).length
  const copies = (html.match(/<button title="复制代码" class="copy">/g) ?? []).length
  check(blocks === copies, `${route}: ${blocks} code blocks but ${copies} copy buttons`)
  check(!/@include:/.test(html), `${route}: unprocessed @include (missing canonical file?)`)
}

// Standalone demos are generated after VitePress rendering. Keep their real
// targets and browser bootstraps in the normal site acceptance gate.
for (const [name, file] of [['project-board', 'project.md'], ['expense-report', 'expenses.md'], ['retrieval-lab', 'evaluation.md']]) {
  const page = join(dist, 'demos', name, 'index.html')
  check(existsSync(page), `missing standalone demo ${name}`)
  if (!existsSync(page)) continue
  const html = read(page)
  check(html.includes('type="module"') && html.includes('/demos/boot.mjs'), `${name}: missing browser demo entry`)
  check(html.includes('mddb-demo-seed'), `${name}: missing canonical fixture payload`)
  check(!/href="http:\/\/127\.0\.0\.1/.test(html), `${name}: public link points to localhost`)
  check(read(join(dist, 'demos', name, file)) === read(join(repo, 'examples', name, file)), `${name}: Markdown download drifted`)
  if (name === 'retrieval-lab') {
    check(html.includes('connectLab(window.mddbLab)'), `${name}: missing sandbox connection`)
    check(html.includes('保存到浏览器') && html.includes('demo-reset-dialog'), `${name}: save/reset boundaries not visible`)
  }
}
for (const file of ['model.mjs', 'boot.mjs', 'demo.css']) check(existsSync(join(dist, 'demos', file)), `missing demo asset ${file}`)

// The primary online demo must be the editable workspace, not report filtering.
const workspacePage = join(dist, 'demos/workspace/index.html')
check(existsSync(workspacePage), 'missing primary editable workspace')
if (existsSync(workspacePage)) {
  const html = read(workspacePage)
  for (const control of ['newDoc', 'import', 'download', 'preview', 'save', 'copyPrompt']) check(html.includes(`id="${control}"`), `workspace missing ${control}`)
  check(html.includes('workspace.request(') && !html.includes('await fetch('), 'workspace must use browser-local transport')
  const bundle = JSON.parse(read(join(dist, 'demos/workspace/engine.json')))
  for (const name of ['blocks.py', 'workspace.py', 'markdown.py', 'storage.py']) check(bundle[name] === read(join(repo, 'mddb', name)), `workspace engine drift: ${name}`)
}
for (const name of ['client.mjs','worker.mjs','transport.mjs','bridge.py','runtime/pyodide.mjs','runtime/pyodide.asm.mjs','runtime/pyodide.asm.wasm','runtime/python_stdlib.zip']) check(existsSync(join(dist,'demos/workspace',name)), `workspace runtime missing ${name}`)
const homepage = read(pagePath('/'))
check(homepage.includes('复制给我的 AI') && homepage.includes('给 AI 的接入提示词预览'), 'home must offer previewed AI handoff prompt')
check(homepage.includes('mddb skill install --target .agents/skills') && homepage.includes('https://mddb.peiiii.com/llms.txt'), 'home handoff must contain install and authoritative discovery links')
check(read(join(site,'.vitepress/theme/AIOnboarding.vue')).includes('var(--vp-button-brand-bg)'), 'home copy action must reuse contrast-verified button colors')

// 2. Internal links and anchors -------------------------------------------------
const ids = new Map()
const idsOf = (file) => {
  if (!ids.has(file)) ids.set(file, new Set([...read(file).matchAll(/\sid="([^"]+)"/g)].map((m) => decode(m[1]))))
  return ids.get(file)
}
const resolveRoute = (route) => {
  const candidates = route.endsWith('/') ? [`${route}index.html`] : [route, `${route}.html`, `${route}/index.html`]
  return candidates.map((c) => join(dist, c)).find((c) => existsSync(c) && statSync(c).isFile())
}
let links = 0
for (const file of htmlFiles) {
  const from = '/' + relative(dist, file).split(sep).join('/')
  for (const [, raw] of read(file).matchAll(/\shref="([^"]+)"/g)) {
    const href = decode(raw)
    if (/^(https?:|mailto:|\/\/|data:)/.test(href)) continue
    links++
    const [pathPart, hash] = href.split('#')
    const target = pathPart === '' ? file : resolveRoute(new URL(pathPart, `https://x${from}`).pathname)
    if (!target) {
      fail(`${from}: broken link ${href}`)
      continue
    }
    if (hash && target.endsWith('.html') && !idsOf(target).has(decodeURIComponent(hash))) fail(`${from}: missing anchor ${href}`)
  }
}
check(links > 100, `suspiciously few internal links (${links})`)

// 3. Canonical content rendered ----------------------------------------------------
const plain = (line) => line.replace(/\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/[`*_]/g, '').trim()
const includes = [
  ['/reference/cli', 'docs/cli.md', 3],
  ['/reference/resource-api', 'docs/resource-api.md', 3],
  ['/skill/', 'skills/mddb/SKILL.md', 8],
  ['/skill/references/resources', 'skills/mddb/references/resources.md', 3],
  ['/examples/', 'examples/README.md', 3]
]
for (const [route, source, from] of includes) {
  const lines = read(join(repo, source)).split(/\r?\n/).slice(from - 1)
  const page = text(body(route))
  const first = plain(lines.find((l) => l.trim()) ?? '')
  check(first && page.includes(first.slice(0, 30)), `${route}: canonical ${source} not rendered`)
  for (const heading of lines.filter((l) => /^##+ /.test(l))) {
    check(page.includes(plain(heading.replace(/^#+ /, ''))), `${route}: heading "${heading}" from ${source} missing`)
  }
}
const snippets = [
  ['/guide/quickstart', 'mddb/assets/quickstart.md'],
  ['/examples/project-board', 'examples/project-board/project.md'],
  ['/examples/expense-report', 'examples/expense-report/expenses.md'],
  ['/examples/retrieval-lab', 'examples/retrieval-lab/evaluation.md']
]
for (const [route, source] of snippets) {
  const page = text(body(route))
  for (const line of read(join(repo, source)).split(/\r?\n/).filter((l) => l.trim())) {
    if (!page.includes(line)) {
      fail(`${route}: line from ${source} not rendered: ${line}`)
      break
    }
  }
  checks++
}

// 4. Drift guard: CLI surface and resource actions -------------------------------
const cliSource = read(join(repo, 'mddb/cli.py'))
const commands = new Set([...cliSource.matchAll(/add_parser\('([a-z]+)'/g)].map((m) => m[1]))
for (const m of cliSource.matchAll(/for name in \(([^)]*)\)/g)) for (const c of m[1].matchAll(/'([a-z]+)'/g)) commands.add(c[1])
const flags = new Set([...cliSource.matchAll(/add_argument\('(-{1,2}[a-z-]+)'/g)].map((m) => m[1]))
const choices = [...cliSource.matchAll(/choices=\[([^\]]*)\]/g)].flatMap((m) => [...m[1].matchAll(/'([a-z]+)'/g)].map((c) => c[1]))
check(commands.size >= 13 && flags.size >= 10, 'could not parse mddb/cli.py')
const cliPage = text(body('/reference/cli'))
for (const c of commands) check(new RegExp(`mddb ${c}\\b`).test(cliPage), `CLI command "${c}" undocumented in /reference/cli`)
for (const f of flags) check(cliPage.includes(f), `CLI flag "${f}" undocumented in /reference/cli`)
for (const c of choices) check(cliPage.includes(c), `CLI choice "${c}" undocumented in /reference/cli`)

const workspaceSource = read(join(repo, 'mddb/workspace.py'))
const actionBlock = workspaceSource.match(/fields = \{([\s\S]*?)\}\s*\n/)?.[1] ?? ''
const actions = [...actionBlock.matchAll(/'([a-z_]+)': \{/g)].map((m) => m[1]).filter((a) => a !== 'append')
check(actions.length >= 8, 'could not parse resource actions from mddb/workspace.py')
for (const route of ['/reference/resource-api', '/guide/lists-and-tables']) {
  const page = text(body(route))
  for (const action of actions) check(page.includes(action), `${route}: action "${action}" undocumented`)
}
const routesInSource = [...workspaceSource.matchAll(/'(\/api\/[a-z]+)'/g)].map((m) => m[1]).filter((r) => !['/api/save', '/api/preview', '/api/export'].includes(r))
const apiPage = text(body('/reference/resource-api'))
for (const r of new Set(routesInSource)) check(apiPage.includes(r), `/reference/resource-api: endpoint ${r} undocumented`)

// Statements the design requires to be stated correctly.
const all = htmlFiles.map((f) => text(read(f))).join('\n')
check(all.includes('npm install -g @peiiii/mddb'), 'normal npm install command missing')
check(/尚未发布到 PyPI/.test(text(body('/guide/installation'))), 'installation page must state PyPI is not used')
check(/不支持原生 Windows/.test(text(body('/guide/installation'))), 'installation page must state native Windows is unsupported')
check(/Python[^。]*3\.10/.test(text(body('/guide/installation'))) && /Node\.js[^。]*18/.test(text(body('/guide/installation'))), 'Python 3.10+/Node 18+ requirement missing')
check(text(body('/guide/safe-writes')).includes('409'), 'revision conflict (409) not explained')

// 5. Search ----------------------------------------------------------------------
const indexFile = files.find((f) => /@localSearchIndexroot\.[\w-]+\.js$/.test(f))
check(Boolean(indexFile), 'local search index missing')
if (indexFile) {
  const { default: serialized } = await import(pathToFileURL(indexFile).href)
  const index = MiniSearch.loadJSON(serialized, {
    fields: ['title', 'titles', 'text'],
    storeFields: ['title', 'titles'],
    tokenize,
    searchOptions: { boost: { title: 4, text: 2, titles: 1 }, ...searchOptions }
  })
  const expectations = [
    ['工作空间', '/guide/workspace'],
    ['版本冲突', '/guide/safe-writes'],
    ['item_add', '/reference/resource-api'],
    ['dry-run', '/guide/quickstart'],
    ['pipx', '/guide/installation'],
    ['报销', '/examples/expense-report'],
    ['备忘卡片', '/guide/lists-and-tables'],
    ['Skill', '/guide/agent'],
    ['revision', '/reference/resource-api']
  ]
  for (const [query, route] of expectations) {
    const hits = index.search(query).slice(0, 10).map((r) => r.id.split('#')[0])
    check(hits.includes(route), `search "${query}" should find ${route} (top: ${hits.slice(0, 5).join(', ')})`)
  }
  check(index.search('不存在的词语组合xyz').length === 0, 'search returns results for nonsense')
}

// 6. Brand button contrast ------------------------------------------------------------
// Resolve the effective custom properties from the built CSS (VitePress's own
// rules included, in cascade order) for the light (:root) and dark (.dark) theme.
const css = files.filter((f) => f.endsWith('.css')).map(read).join('\n')
const themeVars = (dark) => {
  const vars = {}
  for (const [, selectors, block] of css.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    const list = selectors.split(',').map((s) => s.trim())
    if (!(list.includes(':root') || (dark && list.includes('.dark')))) continue
    for (const [, name, value] of block.matchAll(/(--[\w-]+)\s*:\s*([^;]+)/g)) vars[name] = value.trim()
  }
  return vars
}
const resolveVar = (vars, value, depth = 0) => {
  const ref = value?.match(/^var\((--[\w-]+)\)$/)
  return ref && depth < 10 ? resolveVar(vars, vars[ref[1]], depth + 1) : value
}
const luminance = (hex) => {
  const full = hex.length === 4 ? '#' + [...hex.slice(1)].map((c) => c + c).join('') : hex
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(full.slice(i, i + 2), 16) / 255).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}
const contrast = (a, b) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (hi + 0.05) / (lo + 0.05)
}
const contrastReport = []
for (const [theme, dark] of [['light', false], ['dark', true]]) {
  const vars = themeVars(dark)
  for (const state of ['', 'hover-', 'active-']) {
    const fg = resolveVar(vars, vars[`--vp-button-brand-${state}text`])
    const bg = resolveVar(vars, vars[`--vp-button-brand-${state}bg`])
    const ok = /^#[0-9a-f]{3,6}$/i.test(fg ?? '') && /^#[0-9a-f]{3,6}$/i.test(bg ?? '')
    const ratio = ok ? contrast(fg, bg) : 0
    const label = `${theme} ${state ? state.slice(0, -1) : 'normal'}`
    contrastReport.push(`${label}: ${fg} on ${bg} = ${ratio.toFixed(2)}:1`)
    check(ratio >= 4.5, `brand button ${label} contrast ${fg} on ${bg} is ${ratio.toFixed(2)}:1 (< 4.5)`)
  }
}

// Touch/narrow screens: copy button visible, language label moved clear of it.
const touchBlock = css.match(/@media \(hover: ?none\), ?\(max-width: ?639px\)\{([\s\S]*?\})\}/)?.[1] ?? ''
check(/>button\.copy\{[^}]*opacity:1/.test(touchBlock), 'copy button not visible on touch/narrow screens')
check(/>span\.lang[^{]*\{[^}]*right:48px[^}]*opacity:1/.test(touchBlock), 'language label not moved clear of the copy button on touch/narrow screens')
check(css.lastIndexOf('@media (hover: none)') > css.indexOf('>button.copy{direction'), 'copy button override must come after VitePress rules')

// Search dismissal returns focus to its trigger (theme/search-focus.ts).
const themeChunk = files.find((f) => /[\\/]chunks[\\/]theme\.[\w-]+\.js$/.test(f))
const themeJs = themeChunk ? read(themeChunk) : ''
check(themeJs.includes('".DocSearch-Button"') && themeJs.includes('preventScroll:!0'), 'search focus-return module missing from theme bundle')
check(/enhanceApp\(\)\{typeof window<"u"&&\w+\(\)\}/.test(themeJs), 'search focus-return module not installed in enhanceApp')

// 7. Required AI access gate ---------------------------------------------------------
// Raw Skill/contract files and llms.txt must be byte-identical to canonical
// repository files, served as UTF-8 text, and every link must resolve.
const escapeRegExp = (value) => value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
const aiFail = (message) => fail(`[AI gate] ${message}`)
const aiCheck = (ok, message) => {
  checks++
  if (!ok) aiFail(message)
}
const distFile = (path) => join(dist, ...path.split('/').filter(Boolean))
const raw = aiFiles()
aiCheck(raw.length >= 5, `expected Skill files plus two contracts, found ${raw.length}`)
for (const [source, path] of raw) {
  const built = distFile(path)
  aiCheck(existsSync(built) && readFileSync(built).equals(readFileSync(join(repo, source))), `${path} missing or not byte-identical to ${source}`)
}
for (const required of ['skills/mddb/SKILL.md', 'skills/mddb/references/resources.md', 'docs/cli.md', 'docs/resource-api.md']) {
  aiCheck(raw.some(([source]) => source === required), `${required} not published`)
}
const builtSkill = distFile('/skills/mddb/SKILL.md')
aiCheck(existsSync(builtSkill) && /^---\r?\nname: mddb\r?\n/.test(read(builtSkill)), 'raw SKILL.md lost its frontmatter')
for (const [source, path] of raw.filter(([source]) => source.endsWith('.md'))) {
  for (const [, target] of read(join(repo, source)).matchAll(/\]\(([^)#]+)(#[^)]*)?\)/g)) {
    if (/^[a-z]+:/.test(target)) continue
    const resolved = new URL(target, `https://x${path}`).pathname
    aiCheck(existsSync(distFile(resolved)), `${path}: relative link ${target} does not resolve on the site`)
  }
}

const llmsPath = join(dist, 'llms.txt')
const llms = existsSync(llmsPath) ? read(llmsPath) : ''
aiCheck(llms === llmsTxt(), 'llms.txt missing or stale')
aiCheck(/^# MDDB\n\n> /.test(llms), 'llms.txt must start with "# MDDB" and a summary blockquote')
for (const [, path] of raw) aiCheck(llms.includes(`${SITE_URL}${path}`), `llms.txt does not link ${path}`)
for (const fact of ['npm install -g @peiiii/mddb', 'Python 3.10+', 'Node.js 18+', 'not published on PyPI', 'Native Windows is not supported', '127.0.0.1:8772', '409']) {
  aiCheck(llms.includes(fact), `llms.txt missing fact: ${fact}`)
}
const readme = read(join(repo, 'README.md'))
aiCheck(readme.includes('npm install -g @peiiii/mddb') && readme.includes("pipx install 'git+https://github.com/Peiiii/mddb.git#v0.1.0'"), 'llms.txt install commands no longer match README.md')

// Every absolute link to the site, in llms.txt and in pages, must exist in the build.
const ownLinks = new Set()
for (const content of [llms, ...htmlFiles.map(read)]) {
  for (const [url] of content.matchAll(new RegExp(escapeRegExp(SITE_URL) + '[^\\s)"<>\'`&]*', 'g'))) ownLinks.add(url)
}
for (const url of ownLinks) {
  const path = decodeURIComponent(new URL(url).pathname)
  aiCheck(path === '/' || existsSync(distFile(path)) || Boolean(resolveRoute(path)), `link ${url} does not exist in the build`)
}
const aiPage = text(body('/guide/ai-access'))
for (const [, path] of [...raw, ['', '/llms.txt']]) aiCheck(aiPage.includes(path), `/guide/ai-access does not mention ${path}`)
aiCheck(read(pagePath('/')).includes('rel="alternate" type="text/plain" href="/llms.txt"'), 'pages do not advertise llms.txt')

const headers = read(join(dist, '_headers'))
// A rule block: the path line, then indented header lines, one of them the Content-Type.
const headerRule = (path, type) =>
  new RegExp(`^${escapeRegExp(path)}\\r?\\n(?:  .*\\r?\\n)*?  Content-Type: ${escapeRegExp(type)}; charset=utf-8`, 'm').test(headers)
aiCheck(headerRule('/llms.txt', 'text/plain'), '_headers: llms.txt must be text/plain; charset=utf-8')
aiCheck(headerRule('/docs/*', 'text/markdown'), '_headers: /docs/* must be text/markdown; charset=utf-8')
aiCheck(headerRule('/skills/mddb/SKILL.md', 'text/markdown'), '_headers: SKILL.md must be text/markdown; charset=utf-8')
aiCheck(headerRule('/skills/mddb/references/*', 'text/markdown'), '_headers: Skill references must be text/markdown; charset=utf-8')
aiCheck(headerRule('/skills/mddb/agents/*', 'text/yaml'), '_headers: Skill agent metadata must be text/yaml; charset=utf-8')
for (const [, path] of raw) {
  const covered = ['/docs/', '/skills/mddb/references/', '/skills/mddb/agents/'].some((prefix) => path.startsWith(prefix)) || path === '/skills/mddb/SKILL.md'
  aiCheck(covered, `_headers has no Content-Type rule covering ${path}`)
}

// Custom domain only; no leftover workers.dev hostname.
const wrangler = JSON.parse(read(join(site, 'wrangler.jsonc')).replace(/^\s*\/\/.*$/gm, ''))
aiCheck(wrangler.workers_dev === false, 'wrangler.jsonc: workers_dev must be false')
aiCheck(JSON.stringify(wrangler.routes) === JSON.stringify([{ pattern: new URL(SITE_URL).host, custom_domain: true }]), `wrangler.jsonc: routes must be the ${new URL(SITE_URL).host} custom domain`)
for (const file of [...files, join(repo, 'README.md'), join(repo, 'README.zh-CN.md'), join(site, 'README.md')]) {
  if (/\.(html|js|xml|txt|md|ya?ml)$/.test(file)) aiCheck(!read(file).includes('workers.dev'), `${relative(repo, file)} still references workers.dev`)
}
const aiGateFailures = failures.filter((f) => f.startsWith('[AI gate]')).length

// 8. Privacy ------------------------------------------------------------------------
const textual = files.filter((f) => /\.(html|js|css|xml|svg|txt|json|md|ya?ml)$|_headers$/.test(f))
const forbidden = [
  [/[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.(?:com|net|org|io|cn|dev)\b/, 'email address'],
  [/[A-Za-z]:\\Users\\|\/Users\/[a-z]|\/home\/[a-z]/i, 'local machine path'],
  [/-----BEGIN [A-Z ]*PRIVATE KEY-----/, 'private key'],
  [/\b(?:npm_[A-Za-z0-9]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b/, 'access token'],
  [/CLOUDFLARE_API_TOKEN\s*[=:]\s*\S{10,}/, 'Cloudflare token']
]
for (const file of textual) {
  const content = read(file)
  for (const [pattern, label] of forbidden) {
    const match = content.match(pattern)
    if (match) fail(`${relative(dist, file)}: possible ${label}: ${match[0].slice(0, 40)}`)
  }
}
checks += textual.length

if (failures.length) {
  console.error(`Site check failed (${failures.length} of ${checks}):`)
  if (aiGateFailures) console.error(`Required AI access gate FAILED (${aiGateFailures} findings, marked [AI gate]).`)
  for (const f of failures) console.error(`  - ${f}`)
  process.exit(1)
}
console.log(`Brand button contrast:\n  ${contrastReport.join('\n  ')}`)
console.log(`AI access gate OK: ${raw.length} raw files + llms.txt, ${ownLinks.size} site URLs resolved.`)
console.log(`Site check OK: ${routes.length} pages, ${links} internal links, ${commands.size} CLI commands, ${flags.size} flags, ${actions.length} resource actions, ${checks} checks.`)
