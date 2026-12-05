#!/usr/bin/env python3
"""Reuse the shipped editable workspace and Python engine in a browser worker."""
import json
from pathlib import Path
import shutil
import sys
ROOT = Path(__file__).resolve().parents[2]

RUNTIME = ['pyodide.mjs','pyodide.asm.mjs','pyodide.asm.wasm','python_stdlib.zip','pyodide-lock.json']

def build(out):
    target = out / 'demos/workspace'; target.mkdir(parents=True, exist_ok=True)
    runtime = target / 'runtime'; runtime.mkdir(exist_ok=True)
    shutil.copytree(ROOT/'site/workspace/licenses',runtime/'licenses',dirs_exist_ok=True)
    shutil.copyfile(ROOT/'site/node_modules/pyodide/README.md',runtime/'README.md')
    for name in RUNTIME: shutil.copyfile(ROOT/'site/node_modules/pyodide'/name, runtime/name)
    for name in ['bridge.py','client.mjs','worker.mjs','transport.mjs','NOTICES.md']:
        shutil.copyfile(ROOT/'site/workspace'/name,target/name)
    sources = {p.name:p.read_bytes().decode('utf-8') for p in (ROOT/'mddb').glob('*.py')}
    (target/'engine.json').write_text(json.dumps(sources,ensure_ascii=False))
    seed = {p.name:p.read_text() for p in (ROOT/'mddb/assets/workspace/documents').glob('*.md')}
    encoded = json.dumps(seed,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    html = (ROOT/'mddb/assets/workspace/index.html').read_text()
    html = html.replace('    <script>','    <script type="module">\n      import { workspace } from "/demos/workspace/client.mjs";',1)
    html = html.replace('await fetch(', 'await workspace.request(')
    html = html.replace('new WorkspaceApp();','window.mddbWorkspaceApp = new WorkspaceApp();')
    html = html.replace('"/?resource="', '"/demos/workspace/?resource="')
    html = html.replace('api = new URL(r.api_url, location.origin).href;', 'api = "window.mddbWorkspace.request(" + JSON.stringify(r.api_url) + ")";')
    html = html.replace('本机独立页面（可管理当前区块）','浏览器独立页面（同一浏览器可管理当前区块）')
    html = html.replace('Agent 资源 API（GET 读取，POST 修改）','浏览器内接口（不是公开 HTTP API）')
    html = html.replace('再附上你的具体修改需求交给本机 AI。','再附上你的具体修改需求交给 AI；演示数据需由当前浏览器访问。')
    start = html.index('        download = () => {')
    end = html.index('\n        };',start)+len('\n        };')
    html = html[:start]+'''        download = async () => {
          if (!this.payload) return;
          try { await workspace.download(this.payload.name); this.toast("已导出 Markdown"); }
          catch (error) { this.error(error.message); }
        };'''+html[end:]
    style = '''<style>
    .workspace-demo-note{font:13px/1.6 system-ui;padding:10px 24px;color:#214d3d;background:#eaf4ed;border-bottom:1px solid #cadbce;display:flex;gap:14px;align-items:center;flex-wrap:wrap}
    .workspace-demo-note a{color:#16634d;font-weight:650;min-height:28px;display:inline-flex;align-items:center}
    .workspace-demo-note span{flex:1;min-width:220px}
    .workspace-demo-note a:focus-visible{outline:2px solid #16634d;outline-offset:2px}
    body{display:flex;flex-direction:column;height:100dvh}
    #app{flex:1;min-height:0;height:auto}
    @media(max-width:700px){.workspace-demo-note{padding:8px 14px;gap:4px 14px;font-size:12px}.workspace-demo-note span{flex-basis:100%}}
    </style>'''
    html = html.replace('  <body>',style+'\n  <body>\n<script id="workspace-seed" type="application/json">'+encoded+'</script>\n<aside class="workspace-demo-note"><a href="/">MDDB</a><span>完整编辑体验 · 列表 / 待办 / 表格 · 数据保存在当前浏览器，可导出 Markdown</span><a href="/guide/ai-access">交给 AI</a><a href="/examples/">其他案例</a></aside>',1)
    html = html.replace('正在打开你的工作空间…','正在加载工作空间引擎（首次约需下载13MB，稍候即可直接编辑）…')
    assert 'await fetch(' not in html and 'workspace.request(' in html
    (target/'index.html').write_text(html)
    print('Built canonical editable workspace with self-hosted Python worker.')
if __name__ == '__main__': build(Path(sys.argv[1]))
