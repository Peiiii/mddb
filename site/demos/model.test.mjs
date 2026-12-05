import test from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { resolve } from 'node:path'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { applyAction, Sandbox, revision } from './model.mjs'
const root = fileURLToPath(new URL('../../', import.meta.url))
const python = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3')
function parse(source) {
  return JSON.parse(execFileSync(python, ['-c', 'import sys,json;from mddb.namespace import Namespace;print(json.dumps(Namespace(sys.stdin.read(),"evaluation.md").dump(),ensure_ascii=False))'], {cwd:root, input:source, encoding:'utf8'}))
}
const source = readFileSync(resolve(root, 'examples/retrieval-lab/evaluation.md'), 'utf8')
const seed = {source, data:parse(source)}
const memory = () => {
  const map = new Map()
  return {getItem:key=>map.get(key)??null, setItem:(key,value)=>map.set(key,value), removeItem:key=>map.delete(key)}
}
const actions = [
  {action:'case', id:12, score:99, ms:199},
  {action:'case', id:1, score:0, ms:10000},
  {action:'gates', min_score:80, pass_rate:90, p95_ms:350},
  {action:'review', summary:'复验已完成。\n保留多行、中文与 | 字符；<script> 只是文本。'},
  {action:'check', index:2, done:true},
  {action:'check', index:0, done:false}
]
test('every finite action produces Markdown the real MDDB engine reads identically', () => {
  let current = seed
  for (const action of actions) {
    current = applyAction(current, action)
    assert.deepEqual(parse(current.source), current.data)
  }
  assert.equal(seed.source, source)
  assert.equal(seed.data.tables.cases.rows[11].score, null)
  assert.equal(applyAction(seed, actions[0]).source.replace('| 99 | 199 |', '| | |'), source)
})
test('preview is nonwriting; save persists and reload replays; stale writes conflict', async () => {
  const storage=memory(), app=new Sandbox(seed,storage), original=await app.payload()
  const options={method:'POST',body:JSON.stringify({...actions[0],revision:original.revision})}
  assert.equal((await app.request('/api/preview',options)).status,200)
  assert.deepEqual(await app.payload(),original)
  assert.equal(storage.getItem(app.key),null)
  const saved=await (await app.request('/api/save',options)).json()
  assert.notEqual(saved.revision,original.revision)
  assert.equal(saved.data.tables.cases.rows[11].score,99)
  assert.equal((await app.request('/api/save',options)).status,409)
  const reopened=new Sandbox(seed,storage)
  assert.deepEqual(await reopened.payload(),await app.payload())
  reopened.reset()
  assert.equal((await reopened.payload()).source,source)
  assert.equal(storage.getItem(app.key),null)
})
test('invalid inputs, failed storage and corrupt history do not fabricate successful writes', async () => {
  for (const action of [
    {action:'case',id:1,score:101,ms:100}, {action:'case',id:999,score:80,ms:100},
    {action:'gates',min_score:80,pass_rate:90,p95_ms:0},
    {action:'review',summary:'<!-- hidden -->'}, {action:'check',index:999,done:true}
  ]) assert.throws(()=>applyAction(seed,action))
  const storage=memory(), app=new Sandbox(seed,storage), before=await app.payload()
  storage.setItem=()=>{throw Error('storage unavailable')}
  const response=await app.request('/api/save',{method:'POST',body:JSON.stringify({...actions[0],revision:before.revision})})
  assert.equal(response.status,422)
  assert.deepEqual(await app.payload(),before)
  const corrupt=new Sandbox(seed,{getItem:()=>'{invalid'})
  assert.equal(corrupt.current.source,source)
  assert.ok(corrupt.warning)
  assert.equal((await app.request('/api/nope')).status,404)
  assert.match(await revision(source),/^[0-9a-f]{64}$/)
})
