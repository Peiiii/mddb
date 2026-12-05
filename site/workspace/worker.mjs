import { loadPyodide } from './runtime/pyodide.mjs'
let python
const ready = (async () => {
  python = await loadPyodide({indexURL:new URL('./runtime/',import.meta.url).href})
  const bundle = await (await fetch(new URL('./engine.json',import.meta.url))).json()
  python.FS.mkdirTree('/app/mddb')
  for (const [name, source] of Object.entries(bundle)) python.FS.writeFile('/app/mddb/'+name, source)
  python.runPython('import sys; sys.path.insert(0,"/app")')
  const bridge = await (await fetch(new URL('./bridge.py',import.meta.url))).text()
  python.runPython(bridge)
})()
let queue = Promise.resolve()
self.onmessage = ({data}) => {
  queue = queue.then(async () => {
    try {
      await ready
      python.globals.set('browser_request_json', JSON.stringify(data.request))
      const result = JSON.parse(python.runPython('dispatch(json.loads(browser_request_json))'))
      self.postMessage({id:data.id, result})
    } catch (error) { self.postMessage({id:data.id, error:error.message}) }
  })
}
