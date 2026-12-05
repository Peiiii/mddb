import { Sandbox } from './model.mjs'
const seed = JSON.parse(document.getElementById('mddb-demo-seed').textContent)
const writable = document.body.dataset.demo === 'retrieval-lab'
const storage = {
  getItem: key => localStorage.getItem(key),
  setItem: (key, value) => localStorage.setItem(key, value),
  removeItem: key => localStorage.removeItem(key)
}
const sandbox = writable ? new Sandbox(seed, storage) : null
window.mddbDemo = { request: (...args) => sandbox.request(...args) }
const note = document.getElementById('demo-notice')
if (sandbox?.warning) note.textContent = sandbox.warning
function download() {
  const source = sandbox ? sandbox.current.source : seed.source
  const link = document.createElement('a'), url = URL.createObjectURL(new Blob([source], {type:'text/markdown;charset=utf-8'}))
  link.href = url; link.download = seed.data.namespace; link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
  note.textContent = '已生成 Markdown 下载；可用本机 MDDB 继续查询和编辑。'
}
document.getElementById('demo-download').onclick = download
if (writable) {
  const dialog = document.getElementById('demo-reset-dialog'), opener = document.getElementById('demo-reset')
  opener.onclick = () => dialog.showModal()
  document.getElementById('demo-reset-cancel').onclick = () => dialog.close()
  dialog.onclose = () => opener.focus()
  document.getElementById('demo-reset-confirm').onclick = async () => {
    try {
      sandbox.reset(); dialog.close(); await window.mddbLab.load()
      note.textContent = '已恢复初始示例；其他访客的数据不受影响。'
    } catch { note.textContent = '未能清除浏览器存档，请检查浏览器存储权限。' }
  }
}
export function connectLab(lab) {
  const refresh = lab.connection
  lab.connection = () => {
    refresh()
    document.getElementById('connection').textContent = '在线演示 · 修改仅保存在当前浏览器 · 可下载 Markdown'
  }
  lab.connection()
}
