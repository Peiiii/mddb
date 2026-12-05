import test from 'node:test'
import assert from 'node:assert/strict'
import { createTransport } from './transport.mjs'
function fixture(){let raw=null;return {getItem:()=>raw,setItem:(_,v)=>{raw=v}}}
const seed={'demo.md':'# Demo'}
test('failed browser storage never acknowledges a save; errors preserve the previous snapshot',async()=>{
 const storage=fixture();storage.setItem=()=>{throw Error('quota exceeded')}
 const request=createTransport({storage,seed,origin:'https://example.test',call:async()=>({status:200,data:{saved:true},documents:{'demo.md':'new'}})})
 let r=await request('/api/save',{method:'POST'});assert.equal(r.status,422);assert.match((await r.json()).error,/quota/);assert.equal(storage.getItem(),null)
})
test('reads are nonwriting, serialized writes see fresh state and reload reads it',async()=>{
 const storage=fixture(),seen=[]
 const call=async r=>{seen.push(structuredClone(r.documents));return {status:200,data:{source:r.documents['demo.md']},documents:{'demo.md':r.documents['demo.md']+'!'}}}
 const request=createTransport({storage,seed,call,origin:'https://example.test'})
 await request('/api/document');assert.equal(storage.getItem(),null)
 await Promise.all([request('/api/save',{method:'POST'}),request('/api/save',{method:'POST'})])
 assert.equal(JSON.parse(storage.getItem())['demo.md'],'# Demo!!')
 assert.equal(seen[2]['demo.md'],'# Demo!')
 const reopened=createTransport({storage,seed,call,origin:'https://example.test'})
 assert.equal((await (await reopened('/api/document')).json()).source,'# Demo!!')
})
test('concurrent browser changes conflict and malformed storage is preserved',async()=>{
 const storage=fixture()
 const request=createTransport({storage,seed,origin:'https://example.test',call:async()=>{storage.setItem(null,'{"demo.md":"other tab"}');return {status:200,data:{},documents:seed}}})
 assert.equal((await request('/api/save',{method:'POST'})).status,409)
 assert.equal(JSON.parse(storage.getItem())['demo.md'],'other tab')
 storage.setItem(null,'malformed')
 assert.equal((await request('/api/document')).status,422)
 assert.equal(storage.getItem(),'malformed')
})
