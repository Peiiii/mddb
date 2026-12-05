// Persist only a successful, current transaction. Reads never rewrite a save.
export function createTransport({storage,seed,call,origin,lock}) {
  const key='mddb-editable-workspace-v1'
  let queue=Promise.resolve()
  async function transaction(path,options={}) {
    const raw=storage.getItem(key)
    let documents
    if(raw===null) documents=seed
    else {
      try {documents=JSON.parse(raw)}
      catch {throw Error('浏览器存档无法读取，原始存档已保留，请勿清除站点数据。')}
    }
    const method=options.method||'GET', body=options.body?JSON.parse(options.body):null
    const result=await call({documents,path,method,body,origin})
    if(method==='POST' && result.status<400) {
      if(storage.getItem(key)!==raw) return Response.json({error:'另一个页面已修改文档，请重新读取。'},{status:409})
      storage.setItem(key,JSON.stringify(result.documents))
    }
    return Response.json(result.data,{status:result.status})
  }
  return (path,options)=>{
    const execute=()=>lock?lock(key,()=>transaction(path,options)):transaction(path,options)
    const response=queue.then(execute).catch(error=>Response.json({error:'未完成：'+error.message},{status:422}))
    queue=response.then(()=>{})
    return response
  }
}
