#!/usr/bin/env python3
"""Run the document workspace and three focused local examples."""
import importlib.util
from pathlib import Path
import shutil
import sys
import threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from mddb import view
spec=importlib.util.spec_from_file_location('retrieval',ROOT/'examples/retrieval-lab/serve.py'); lab=importlib.util.module_from_spec(spec); spec.loader.exec_module(lab)
from mddb import workspace
APPS=[('retrieval-lab','evaluation.md',8769,lab.Handler),('project-board','project.md',8770,view.PreviewHandler),('expense-report','expenses.md',8771,view.PreviewHandler)]
PAGE='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>MDDB 案例目录</title><style>body{font:16px/1.7 system-ui;background:#f3f5f1;color:#153f32;max-width:950px;margin:10vh auto;padding:24px}h1{font-size:44px;letter-spacing:-2px}a{display:block;background:white;color:inherit;border:1px solid #d9e1d9;border-radius:12px;padding:24px;margin:18px 0;text-decoration:none}a:hover{border-color:#16634d}span{font-size:13px;color:#697773}p{max-width:640px}</style><span>MDDB / CASE STUDIES</span><h1>文档就是应用。</h1><a href="http://127.0.0.1:8772/"><strong>通用 Markdown 块工作空间 →</strong><br><span>任意文档、待办、文本、列表与多视图表格</span></a><p>Markdown 保存真实数据；SQL、报告与交互应用从同一个文件读取。以下全部使用合成数据，在本机运行。</p><a href="http://127.0.0.1:8769"><strong>01 / 检索回归实验室 →</strong><br><span>筛选、复验、差异预览、原子写回、签核与发布门槛</span></a><a href="http://127.0.0.1:8770"><strong>02 / 项目进度板 →</strong><br><span>任务与负责人关联、看板分组、筛选与发布清单</span></a><a href="http://127.0.0.1:8771"><strong>03 / 费用报告 →</strong><br><span>预算、分类汇总、报销过滤与明细查询</span></a><p><span>运行数据位于项目 .local/；离线报告位于 artifacts/。修改源文件后点击“重新读取”。</span></p></html>'''
class Hub(view.PreviewHandler):
    def do_GET(self):
        if self.path=='/':
            self.send_response(302); self.send_header('Location','http://127.0.0.1:8772/'); self.send_header('Content-Length','0'); self.end_headers()
        elif self.path=='/examples': self.send(200,PAGE,'text/html')
        else: self.send(404,{'error':'not found'})
def main():
    runtime=ROOT/'.local'; runtime.mkdir(exist_ok=True); servers=[]
    try:
        for name,file,port,handler in APPS:
            folder=runtime/name; folder.mkdir(exist_ok=True); target=folder/file
            if not target.exists(): shutil.copyfile(ROOT/'examples'/name/file,target)
            server=view.server(target,ROOT/'examples'/name/'index.html',port=port,handler=handler); servers.append(server)
        workspace.seed(runtime/'workspace')
        servers.append(workspace.server(runtime/'workspace',8772))
        servers.append(ThreadingHTTPServer(('127.0.0.1',8768),Hub))
        for s in servers[:-1]: threading.Thread(target=s.serve_forever,daemon=True).start()
        view.run(servers[-1])
    finally:
        for s in servers[:-1]: s.shutdown(); s.server_close()
if __name__=='__main__': main()
