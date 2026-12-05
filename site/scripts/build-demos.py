#!/usr/bin/env python3
"""Build standalone browser demos from canonical fixtures/templates with MDDB."""
import json
from pathlib import Path
import shutil
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from mddb.namespace import Namespace
from mddb.view import render

NAMES = [('project-board', 'project.md', '项目进度板'), ('expense-report', 'expenses.md', '费用报告'), ('retrieval-lab', 'evaluation.md', '检索实验室')]

def encoded(value):
    return json.dumps(value, ensure_ascii=False).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')

def build(out):
    target = out / 'demos'
    target.mkdir(parents=True, exist_ok=True)
    for file in ('model.mjs', 'boot.mjs', 'demo.css'):
        shutil.copyfile(ROOT / 'site/demos' / file, target / file)
    for name, filename, title in NAMES:
        folder = ROOT / 'examples' / name
        source = (folder / filename).read_bytes().decode("utf-8")
        data = Namespace(source, filename).dump()
        seed = {'data': data, 'source': source}
        html = (folder / 'index.html').read_text()
        html = html.replace('<html lang="zh-CN">', f'<html lang="zh-CN"><head><title>{title} · MDDB 在线 Demo</title><link rel="stylesheet" href="/demos/demo.css">')
        html = html.replace("</style>", f'</style></head><body data-demo="{name}">', 1)
        html = html.replace('href="http://127.0.0.1:8768/"', 'href="/examples/"')
        html = html.replace('同文件 tasks × owners 关联 · 用 CLI 更新 Markdown 后重新读取', '同一份 Markdown 关联任务与负责人 · 下载源文件后可用本机 CLI 继续编辑')
        writable = name == 'retrieval-lab'
        # Reuse the real example UI; only the public browser transport differs.
        if writable:
            html = html.replace('await fetch(', 'await window.mddbDemo.request(')
            html = html.replace('new Lab();', 'window.mddbLab = new Lab(); connectLab(window.mddbLab);')
            html = html.replace('每次保存写回源文件', '保存到当前浏览器')
            html = html.replace('保存到 Markdown', '保存到浏览器')
            html = html.replace('  <script>', '  <script type="module">\n    import { connectLab } from "/demos/boot.mjs";', 1)
        else:
            html = render(html, data)
            html = html.replace('离线快照 · 可筛选与浏览', '在线演示 · 可筛选与浏览 · 数据由 MDDB 从 Markdown 生成')
            html = html.replace('  <script>', '  <script type="module">\n    import "/demos/boot.mjs";', 1)
        assert html.count('type="module"') == 1, "example script entry changed"
        nav = ''.join(f'<a href="/demos/{slug}/"'+(' aria-current="page"' if slug == name else '')+f'>{label}</a>' for slug, _, label in NAMES)
        banner = f'''<nav class="demo-nav" aria-label="演示导航"><a class="demo-brand" href="/examples/">MDDB / DEMOS</a><div class="demo-links">{nav}</div><a href="/guide/quickstart">使用 MDDB →</a></nav>
        <aside class="demo-info"><span>{'交互沙盒' if writable else '可交互报告'} · 合成数据 · 无需登录</span><p>{'试试复验用例、调整阈值、编辑结论和勾选签核。修改只保存在此浏览器，刷新仍在，可恢复初始示例。' if writable else '试试筛选、搜索和汇总联动。这份报告由真实 MDDB 引擎读取 Markdown 生成，可下载源文件继续使用。'}</p><div class="demo-tools"><button id="demo-download">下载 Markdown</button>{'<button id="demo-reset">恢复示例</button>' if writable else ''}</div><p id="demo-notice" role="status"></p></aside>
        <script id="mddb-demo-seed" type="application/json">{encoded(seed)}</script>
        '''
        if writable:
            banner += '<dialog id="demo-reset-dialog"><h2>恢复初始示例？</h2><p>当前浏览器中的演示修改会清除。可先取消并下载 Markdown。</p><div class="demo-tools"><button id="demo-reset-cancel" autofocus>取消</button><button id="demo-reset-confirm">确认恢复</button></div></dialog>'
        html = html.replace('  <header>', banner + '\n  <header>', 1)
        # Explicit tags make the standalone documents valid, rather than relying on recovery.
        html = html.replace('</html>', '</body></html>')
        page = target / name / 'index.html'; page.parent.mkdir(parents=True, exist_ok=True); page.write_text(html)
        shutil.copyfile(folder / filename, page.parent / filename)
    print('Built three standalone demos from canonical MDDB fixtures.')
if __name__ == '__main__': build(Path(sys.argv[1]))
