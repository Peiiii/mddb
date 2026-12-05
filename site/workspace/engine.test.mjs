import test from 'node:test'
import assert from 'node:assert/strict'
import { loadPyodide } from 'pyodide'
import { readdirSync,readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
const root=fileURLToPath(new URL('../../',import.meta.url))
test('the browser Python workspace preserves full CRUD, previews, revisions and resources', async()=>{
 const python=await loadPyodide()
 python.FS.mkdirTree('/app/mddb')
 for(const name of readdirSync(root+'mddb').filter(n=>n.endsWith('.py')))python.FS.writeFile('/app/mddb/'+name,readFileSync(root+'mddb/'+name))
 python.runPython('import sys;sys.path.insert(0,"/app")')
 python.runPython(readFileSync(root+'site/workspace/bridge.py','utf8'))
 let documents={}
 const call=(path,method='GET',body=null)=>{
   python.globals.set('browser_request_json',JSON.stringify({documents,path,method,body,origin:'https://mddb.peiiii.com'}))
   return JSON.parse(python.runPython('dispatch(json.loads(browser_request_json))'))
 }
 const save=body=>{const r=call('/api/save','POST',body);assert.ok(r.status<400,JSON.stringify(r.data));documents=r.documents;return r.data}
 const source='# 浏览器验收\n\n- 普通条目\n\n- [ ] 原始待办\n\n| 事项 | 状态 |\n| --- | --- |\n| 初始记录 | 待办 |\n'
 let p=save({action:'create',file:'验收.md',source})
 assert.equal(call('/api/save','POST',{action:'create',file:'验收.md',source}).status,409)
 const block=kind=>p.document.blocks.find(b=>b.kind===kind)
 let list=block('list')
 const body={action:'item_add',file:p.name,revision:p.revision,block:list.id,title:'备忘录',body:'正文第一行\n第二行',done:null}
 assert.match(call('/api/preview','POST',body).data.diff,/备忘录/)
 assert.equal(documents['验收.md'],source)
 p=save(body)
 assert.equal(call('/api/save','POST',body).status,409)
 list=block('list');assert.equal(list.items.length,2)
 p=save({action:'item_set',file:p.name,revision:p.revision,block:list.id,index:1,title:'修改过的备忘录',body:'已编辑',done:null})
 assert.equal(block('list').items[1].body,'已编辑')
 p=save({action:'item_delete',file:p.name,revision:p.revision,block:block('list').id,index:1})
 assert.equal(block('list').items.length,1)
 p=save({action:'item_add',file:p.name,revision:p.revision,block:block('tasks').id,title:'新待办',body:'待办详情',done:false})
 p=save({action:'toggle',file:p.name,revision:p.revision,block:block('tasks').id,index:1,done:true})
 assert.equal(block('tasks').items[1].done,true)
 p=save({action:'item_delete',file:p.name,revision:p.revision,block:block('tasks').id,index:1})
 p=save({action:'row_add',file:p.name,revision:p.revision,block:block('table').id,values:['新增记录','进行中']})
 assert.equal(block('table').rows.length,2)
 p=save({action:'row_set',file:p.name,revision:p.revision,block:block('table').id,index:1,values:['修改记录','已完成']})
 p=save({action:'column_add',file:p.name,revision:p.revision,block:block('table').id,name:'备注'})
 assert.equal(block('table').columns.length,3)
 p=save({action:'row_delete',file:p.name,revision:p.revision,block:block('table').id,index:1})
 assert.equal(block('table').rows.length,1)
 let r=call('/api/resources','POST',{file:p.name,revision:p.revision,block:block('table').id})
 assert.equal(r.status,200,JSON.stringify(r.data));documents=r.documents
 const resource=r.data.resources[0]
 assert.match(resource.page_url,/^\/demos\/workspace\/\?resource=/)
 r=call(resource.api_url);assert.equal(r.status,200);assert.equal(r.data.document.blocks[0].kind,'table')
 const prompt=call(resource.api_url+'/prompt').data.prompt
 assert.match(prompt,/不是公开 HTTP API/)
 assert.match(prompt,/SKILL.md/)
 assert.equal(call('/api/nope').status,404)
 assert.equal(call('/api/document?name=..%2Fprivate.md').status,422)
 assert.equal(call('/api/document?name='+encodeURIComponent('验收.md')).data.source,documents['验收.md'])
})
