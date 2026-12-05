"""Browser transport for the canonical workspace handler; no public HTTP server."""
import io
import json
from email.message import Message
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit
from mddb.workspace import Workspace, Handler
import mddb.workspace as workspace_module

# MEMFS has no hard-link syscall. A single worker processes the transient
# filesystem, and the client persists the complete successful transaction.
# Preserve exclusive-create semantics without changing the native core.
def browser_create_file(path, source):
    with Path(path).open('xb') as output:
        output.write(source.encode('utf-8'))
workspace_module.create_file = browser_create_file

DIRECTORY = Path('/visitor-documents')
workspace = Workspace(DIRECTORY)

class Capture(Handler):
    def __init__(self, path, method, body):
        self.path = path
        self.server = SimpleNamespace(workspace=workspace, server_address=('127.0.0.1', 8772))
        self.headers = Message()
        content = json.dumps(body, ensure_ascii=False).encode('utf-8')
        self.headers['Content-Type'] = 'application/json'
        self.headers['Content-Length'] = str(len(content))
        self.rfile = io.BytesIO(content)
        self.result = None
        if method == 'POST': self.do_POST()
        elif method == 'GET': self.do_GET()
        else: self.send(405, {'error': '不支持的演示方法'})
    def send(self, status, data, kind='application/json'):
        self.result = {'status': status, 'data': data}

def restore(documents):
    if not isinstance(documents, dict) or len(documents) > 50:
        raise ValueError('演示最多支持50份文档')
    if sum(len(v.encode('utf-8')) for v in documents.values() if isinstance(v, str)) > 4 * 1024 * 1024:
        raise ValueError('演示文档总计最多4MB，请导出后在本机继续')
    # Validate everything before replacing the transient virtual filesystem.
    for name, source in documents.items():
        workspace.path(name, existing=False)
        if not isinstance(source, str) or '\0' in source or len(source.encode('utf-8')) > 1024 * 1024:
            raise ValueError('演示文档必须为1MB以内UTF-8文本')
    for name in workspace.files(): workspace.path(name).unlink()
    for name, source in documents.items(): workspace.path(name, existing=False).write_bytes(source.encode('utf-8'))

def dispatch(request):
    try:
        restore(request['documents'])
        path = request['path']; method = request.get('method', 'GET')
        if urlsplit(path).path.endswith('/prompt'):
            rid = urlsplit(path).path.split('/')[-2]
            snap, block = workspace.resource(rid)
            prompt = f'''请帮我管理 MDDB 在线工作空间中的这个{block.kind}区块。
先读取 https://mddb.peiiii.com/llms.txt 和 https://mddb.peiiii.com/skills/mddb/SKILL.md ，理解列表条目与表格记录的区别。
当前浏览器独立页面：{request['origin']}/demos/workspace/?resource={rid}
这是当前浏览器独有的演示数据，不是公开 HTTP API。请通过当前浏览器界面读取、预览、保存并回查，只执行我附上的修改要求。不要向本站 /api/ 发请求，也不要假设其他浏览器有相同内容。
若你无法控制当前浏览器，请让我导出 Markdown 后，按 Skill 在本机使用 MDDB 处理；保留源文件和稳定区块标记，不覆盖未经授权的内容。
修改要求：请使用我随此消息提供的具体要求；没有要求时先询问，不自行修改。'''
            result = {'status':200, 'data':{'prompt':prompt, 'kind':block.kind, 'resource_id':rid}}
        else:
            result = Capture(path, method, request.get('body')).result
        if not result: raise ValueError('演示请求没有返回结果')
        result['documents'] = {name: workspace.read(name).text for name in workspace.files()}
        data = result.get('data')
        if isinstance(data, dict):
            if 'resource' in data:
                data['resource']['page_url'] = '/demos/workspace' + data['resource']['page_url']
            for resource in data.get('resources', []):
                resource['page_url'] = '/demos/workspace' + resource['page_url']
        return json.dumps(result, ensure_ascii=False)
    except (ValueError, OSError, KeyError, TypeError) as error:
        return json.dumps({'status':422, 'data':{'error':str(error)}}, ensure_ascii=False)
