import { createTransport } from './transport.mjs'
const worker = new Worker(new URL('./worker.mjs',import.meta.url), {type:'module'})
let sequence = 0, failure
const waiting = new Map()
worker.onmessage = ({data}) => {
  const pending = waiting.get(data.id)
  if (!pending) return
  waiting.delete(data.id)
  data.error ? pending.reject(Error(data.error)) : pending.resolve(data.result)
}
worker.onerror = () => {
  failure = Error('工作空间引擎加载失败，请刷新重试；已保存文档不受影响。')
  for (const pending of waiting.values()) pending.reject(failure)
  waiting.clear()
}
function call(request) {
  if (failure) return Promise.reject(failure)
  return new Promise((resolve,reject) => {
    const id = ++sequence
    waiting.set(id,{resolve,reject})
    worker.postMessage({id,request})
  })
}
const seed = JSON.parse(document.getElementById('workspace-seed').textContent)
const request = createTransport({
  storage: {getItem:key=>localStorage.getItem(key),setItem:(key,value)=>localStorage.setItem(key,value)},
  seed, call, origin:location.origin,
  lock:navigator.locks ? (key,operation)=>navigator.locks.request(key,operation) : null
})
export const workspace = {
  request,
  async download(name) {
    const response = await this.request('/api/document?name='+encodeURIComponent(name))
    const data = await response.json()
    if (!response.ok) throw Error(data.error)
    const url = URL.createObjectURL(new Blob([data.source],{type:'text/markdown;charset=utf-8'}))
    const a=document.createElement('a'); a.href=url; a.download=name; a.click()
    setTimeout(()=>URL.revokeObjectURL(url),1000)
  }
}
window.mddbWorkspace = workspace
