// Finite browser-demo actions over the bundled synthetic fixture, not a SQL engine.
const copy = (value) => structuredClone(value)
function integer(value, min, max) {
  if (!Number.isInteger(value) || value < min || value > max) throw Error(`请输入 ${min}–${max} 之间的整数`)
  return value
}
function region(source, kind, name, transform) {
  const marker = `<!-- mddb:${kind} name=${name}`
  const start = source.indexOf(marker)
  if (start < 0) throw Error('演示数据结构已变化，请恢复示例')
  const body = source.indexOf('-->', start) + 3
  const next = source.indexOf('<!-- mddb:', body)
  const end = next < 0 ? source.length : next
  return source.slice(0, body) + transform(source.slice(body, end)) + source.slice(end)
}
export function applyAction(current, body) {
  const result = copy(current), data = result.data
  switch (body.action) {
    case 'case': {
      const row = data.tables.cases.rows.find(r => r.id === body.id)
      if (!row) throw Error('用例不存在')
      row.score = integer(body.score, 0, 100)
      row.ms = integer(body.ms, 1, 10000)
      let changed = false
      result.source = region(result.source, 'table', 'cases', block => block.split('\n').map(line => {
        const cells = line.split('|')
        if (cells.length === 10 && Number(cells[1].trim()) === row.id) {
          cells[7] = ` ${row.score} `; cells[8] = ` ${row.ms} `
          changed = true
          return cells.join('|')
        }
        return line
      }).join('\n'))
      if (!changed) throw Error('演示表格结构已变化，请恢复示例')
      break
    }
    case 'gates': {
      const gates = { min_score: integer(body.min_score, 0, 100), pass_rate: integer(body.pass_rate, 0, 100), p95_ms: integer(body.p95_ms, 1, 10000) }
      data.objects.gates = gates
      result.source = region(result.source, 'object', 'gates', block => block.replace(/(```json\s*\n)[\s\S]*?(\n```)/, (_, open, close) => open + JSON.stringify(gates) + close))
      break
    }
    case 'review': {
      const summary = body.summary
      if (typeof summary !== 'string' || !summary.trim() || summary.length > 500 || /<!--|-->/.test(summary)) throw Error('评审结论需为 1–500 个字符，且不包含 HTML 注释')
      data.sections.review = summary.trim()
      const start = result.source.indexOf('<!-- mddb:section name=review -->') + '<!-- mddb:section name=review -->'.length
      const end = result.source.indexOf('<!-- /mddb:section -->', start)
      result.source = result.source.slice(0, start) + '\n' + summary.trim() + '\n' + result.source.slice(end)
      break
    }
    case 'check': {
      integer(body.index, 0, data.lists.signoff.length - 1)
      if (typeof body.done !== 'boolean') throw Error('签核状态必须为布尔值')
      data.lists.signoff[body.index].done = body.done
      result.source = region(result.source, 'list', 'signoff', block => {
        let index = -1
        return block.replace(/^(\s*- \[)[ xX](\])/gm, (whole, open, close) => ++index === body.index ? open + (body.done ? 'x' : ' ') + close : whole)
      })
      break
    }
    default: throw Error('不支持的演示动作')
  }
  return result
}
export function difference(before, after) {
  if (before === after) return ''
  const a = before.split('\n'), b = after.split('\n')
  let start = 0, end = 0
  while (start < a.length && start < b.length && a[start] === b[start]) start++
  while (end < a.length - start && end < b.length - start && a[a.length - end - 1] === b[b.length - end - 1]) end++
  return ['--- 当前副本', '+++ 修改后', `@@ 第 ${start + 1} 行 @@`, ...a.slice(start, a.length - end).map(s => '- ' + s), ...b.slice(start, b.length - end).map(s => '+ ' + s)].join('\n')
}
export async function revision(source) {
  const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(source))
  return [...new Uint8Array(bytes)].map(x => x.toString(16).padStart(2, '0')).join('')
}
export class Sandbox {
  constructor(seed, storage, key = 'mddb-demo-retrieval-v1') {
    this.seed = copy(seed); this.current = copy(seed); this.storage = storage; this.key = key
    this.warning = ''
    try {
      const raw = storage.getItem(key)
      if (raw) {
        const saved = JSON.parse(raw)
        if (saved.version !== 1 || saved.seedSource !== seed.source || !Array.isArray(saved.actions) || saved.actions.length > 10000) throw Error('演示存档版本已变化')
        for (const action of saved.actions) this.current = applyAction(this.current, action)
        this.actions = saved.actions
      }
    } catch { this.current = copy(seed); this.warning = '浏览器存档无法读取，已使用初始示例；保存时会尝试重新建立存档。' }
    this.actions ??= []
  }
  async payload() { return { ...copy(this.current), revision: await revision(this.current.source) } }
  async request(path, options = {}) {
    try {
      if (path === '/api/data') return Response.json(await this.payload())
      if (!['/api/save', '/api/preview'].includes(path) || options.method !== 'POST') return Response.json({error:'演示动作不存在'}, {status:404})
      const body = JSON.parse(options.body)
      if (body.revision !== await revision(this.current.source)) return Response.json({error:'副本已变化，请重新读取'}, {status:409})
      const candidate = applyAction(this.current, body), diff = difference(this.current.source, candidate.source)
      if (path === '/api/preview') return Response.json({diff})
      const actions = [...this.actions, body]
      if (actions.length > 10000) throw Error('已达到演示操作上限，请下载后恢复示例')
      // A failed browser write must not be reported as a successful save.
      this.storage.setItem(this.key, JSON.stringify({version:1, seedSource:this.seed.source, actions}))
      this.current = candidate; this.actions = actions
      return Response.json({...await this.payload(), diff})
    } catch (error) { return Response.json({error:'未保存：' + error.message}, {status:422}) }
  }
  reset() {
    this.storage.removeItem(this.key)
    this.current = copy(this.seed); this.actions = []; this.warning = ''
  }
}
