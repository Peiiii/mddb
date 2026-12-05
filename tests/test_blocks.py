import importlib.util
from pathlib import Path
import random
import tempfile
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import json
from mddb.blocks import BlockDocument
from mddb.storage import Snapshot, ConflictError
ROOT=Path(__file__).resolve().parents[1]
from mddb import workspace
MIXED='''---
owner: Me
---
# Notes

**Keep this** paragraph.

- [ ] Read this
- [X] Write that

| Name | Stage | Amount |
| --- | --- | --- |
| One | TODO | 20 |
| Two | DONE | 30 |

- Plain list
- Another item

```python
| Fake | Table |
| --- | --- |
print("not executed")
```

> quoted original

<!-- retained comment -->
'''
class Blocks(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
 def test_BLOCK_01_partition_and_unknown(self):
  for text in [MIXED,'\ufeff'+MIXED.replace('\n','\r\n'),MIXED.rstrip(),'\ufeff','', '```js\nnot closed', '    indented\n    code\n\nend']:
   doc=BlockDocument(text)
   self.assertEqual(''.join(b.raw for b in doc.blocks),text)
   for left,right in zip(doc.blocks,doc.blocks[1:]):self.assertEqual(left.end,right.start)
   if doc.blocks:self.assertEqual((doc.blocks[0].start,doc.blocks[-1].end),(0,len(text)))
  doc=BlockDocument(MIXED);self.assertEqual([b.kind for b in doc.blocks if b.kind not in ('blank','bom')],['frontmatter','heading','text','tasks','table','list','code','unsupported','comment'])
  self.assertEqual(len([b for b in doc.blocks if b.kind=='table']),1)
  self.assertIn('not executed',next(b for b in doc.blocks if b.kind=='code').data['code'])
 def test_BLOCK_02_local_edits(self):
  source='\ufeff'+MIXED.replace('\n','\r\n');doc=BlockDocument(source)
  tasks=next(b for b in doc.blocks if b.kind=='tasks');updated=doc.toggle(tasks.id,0,True)
  self.assertEqual(sum(x!=y for x,y in zip(source,updated)),1);self.assertEqual(len(source),len(updated))
  self.assertEqual(BlockDocument(updated).toggle(tasks.id,0,True),updated)
  for kind,content in [('text','新的 **想法**\n第二行'),('heading','## New heading'),('list','- List A\n- List B')]:
   block=next(b for b in doc.blocks if b.kind==kind);changed=doc.edit(block.id,content)
   self.assertTrue(changed.startswith(source[:block.start]));self.assertTrue(changed.endswith(source[block.end:]));self.assertIn('\r\n',changed)
  readonly=next(b for b in doc.blocks if b.kind=='code')
  with self.assertRaises(ValueError):doc.edit(readonly.id,'do not overwrite')
  with self.assertRaises(ValueError):doc.toggle(tasks.id,True,False)
 def test_BLOCK_03_tables(self):
  doc=BlockDocument(MIXED);table=next(b for b in doc.blocks if b.kind=='table')
  changed=doc.table_change(table.id,'row_set',['literal | pipe\nnext line','DOING',8],index=0)
  current=BlockDocument(changed);target=next(b for b in current.blocks if b.kind=='table');self.assertEqual(target.table.rows[0],['literal | pipe\nnext line','DOING',8]);self.assertTrue(changed.startswith(MIXED[:table.start]));self.assertTrue(changed.endswith(MIXED[table.end:]))
  changed=current.table_change(target.id,'column_add',name='Owner');current=BlockDocument(changed);target=next(b for b in current.blocks if b.kind=='table');self.assertEqual(target.table.columns[-1].name,'Owner')
  changed=current.table_change(target.id,'row_add',values=['Three','TODO',0,'Pei']);current=BlockDocument(changed);target=next(b for b in current.blocks if b.kind=='table');self.assertEqual(len(target.table.rows),3)
  raw=target.raw;changed=current.table_change(target.id,'row_delete',index=1);current=BlockDocument(changed);self.assertEqual(len(next(b for b in current.blocks if b.kind=='table').table.rows),2)
  self.assertEqual(current.edit(target.id,raw),current.text[:current.find(target.id).start]+raw+current.text[current.find(target.id).end:])
  for name in ['Name','bad|name','bad\nname']:
   with self.assertRaises(ValueError):doc.table_change(table.id,'column_add',name=name)
 def test_BLOCK_04_reparse_fallback(self):
  doc=BlockDocument('A paragraph\n');result=doc.edit('b0','- [ ] now a task');self.assertEqual(BlockDocument(result).blocks[0].kind,'tasks')
  bad='<!-- mddb:table name=t pk=id -->\n| id |\n| --- |\n| 1 |\n| 1 |\n\nEditable paragraph\n'
  doc=BlockDocument(bad);self.assertTrue(any(b.kind=='unsupported' for b in doc.blocks));text=next(b for b in doc.blocks if b.kind=='text');self.assertIn('Changed',doc.edit(text.id,'Changed'))
  mixed=bad+'\n## Good table\n| name | value |\n| --- | --- |\n| ok | 2 |\n'
  parsed=BlockDocument(mixed);valid=next(b for b in parsed.blocks if b.kind=='table')
  changed=parsed.table_change(valid.id,'row_set',values=['still good',3],index=0)
  self.assertTrue(changed.startswith(bad));self.assertEqual(next(b for b in BlockDocument(changed).blocks if b.kind=='table').table.rows,[['still good',3]])
  hashes=BlockDocument('# C#\n\n| name |\n| --- |\n| good |\n')
  self.assertEqual(hashes.blocks[0].data['text'],'C#');self.assertEqual(next(b for b in hashes.blocks if b.kind=='table').table.name,'C#')
  mixedlist=BlockDocument('- First\n- [ ] Middle\n- Last\n');self.assertEqual([i['text'] for i in mixedlist.blocks[0].data['items']],['First','Middle','Last'])
  rng=random.Random(7);pieces=['# Heading\n','\n','- [ ] Task\n','```js\n','```\n','<!-- comment -->\n','> quote\n','Plain text\n','| x |\n','| --- |\n','    indented\n']
  for _ in range(150):
   source=''.join(rng.choices(pieces,k=15));self.assertEqual(''.join(b.raw for b in BlockDocument(source).blocks),source)
class WorkspaceHTTP(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.file=self.root/'arbitrary.md';self.file.write_text(MIXED);self.server=workspace.server(self.root,0);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.url=f'http://127.0.0.1:{self.server.server_port}'
  def close():self.server.shutdown();self.server.server_close();self.thread.join()
  self.addCleanup(close)
 def request(self,path='/api/document?name=arbitrary.md',body=None,headers=None):
  headers=headers or {}
  if body is not None:headers.setdefault('Content-Type','application/json')
  request=Request(self.url+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
  try:
   with urlopen(request) as response:return response.status,json.loads(response.read())
  except HTTPError as error:
   with error:return error.code,json.loads(error.read())
 def action(self,action,path='/api/save',revision=None):
  current=self.request()[1];return self.request(path,dict(action,file='arbitrary.md',revision=revision or current['revision']))
 def test_BLOCK_05_HTTP_preview_save_conflict(self):
  p=self.request()[1];tasks=next(b for b in p['document']['blocks'] if b['kind']=='tasks');body={'action':'toggle','block':tasks['id'],'index':0,'done':True};before=self.file.read_bytes()
  self.assertIn('[x]',self.action(body,'/api/preview')[1]['diff']);self.assertEqual(self.file.read_bytes(),before)
  status,saved=self.action(body);self.assertEqual(status,200);self.assertNotEqual(saved['revision'],p['revision']);self.assertEqual(self.request()[1]['revision'],saved['revision'])
  self.assertEqual(self.action(body,revision=p['revision'])[0],409)
  self.file.write_text(self.file.read_text()+'\nexternal new\n');latest=self.file.read_bytes();self.assertEqual(self.action(body,revision=saved['revision'])[0],409);self.assertEqual(self.file.read_bytes(),latest)
 def test_BLOCK_06_new_import_paths(self):
  source='\ufeff# 任意名字\r\n\r\n- [ ] 未预设结构\r\n'
  status,p=self.request('/api/save',{'action':'create','file':'新文档.md','source':source});self.assertEqual(status,201);self.assertEqual((self.root/'新文档.md').read_bytes(),source.encode());self.assertEqual(p['source'],source)
  self.assertEqual(self.request('/api/save',{'action':'create','file':'新文档.md','source':'overwrite'})[0],409);self.assertEqual((self.root/'新文档.md').read_bytes(),source.encode())
  for name in ['../outside.md','/tmp/test.md','bad\\name.md','bad.txt']:
   self.assertEqual(self.request('/api/save',{'action':'create','file':name,'source':'# no'})[0],422)
  outside=Path(self.tmp.name).parent/'no-such-workspace-doc.md';(self.root/'linked.md').symlink_to(outside)
  self.assertEqual(self.request('/api/document?name=linked.md')[0],422)
  self.assertFalse(list(self.root.glob('.mddb-*')))
 def test_BLOCK_07_request_boundaries(self):
  p=self.request()[1];block=next(b for b in p['document']['blocks'] if b['kind']=='text');a={'action':'edit','block':block['id'],'content':'changed','file':'arbitrary.md','revision':p['revision']}
  self.assertEqual(self.request('/api/save',a,{'Origin':'https://evil.test'})[0],403);self.assertEqual(self.request('/api/save',a,{'Content-Type':'text/plain'})[0],415)
  self.assertEqual(self.request('/api/save',dict(a,sql='DROP TABLE x'))[0],422)
  readonly=next(b for b in p['document']['blocks'] if b['kind']=='code');self.assertEqual(self.request('/api/save',dict(a,block=readonly['id']))[0],422)
  self.assertEqual(self.file.read_text(),MIXED)
 def test_BLOCK_08_multi_table_restart(self):
  source=(ROOT/'mddb/assets/workspace/documents/项目记录.md').read_text();self.file.write_text(source);p=self.request()[1];tables=[b for b in p['document']['blocks'] if b['kind']=='table'];self.assertEqual(len(tables),2)
  status,p=self.action({'action':'row_set','block':tables[1]['id'],'index':0,'values':['云服务','基础设施',700,True]});self.assertEqual(status,200)
  # Fresh application instance reads the persisted file without a cache.
  fresh=workspace.Workspace(self.root).payload(workspace.Workspace(self.root).read('arbitrary.md'));new=[b for b in fresh['document']['blocks'] if b['kind']=='table'];self.assertEqual(new[0]['rows'],tables[0]['rows']);self.assertEqual(new[1]['rows'][0][2],700)
 def test_BLOCK_10_export_bytes(self):
  data=('\ufeff'+MIXED.replace('\n','\r\n')).encode('utf-8');self.file.write_bytes(data)
  with urlopen(self.url+'/api/export?name=arbitrary.md') as response:
   self.assertEqual(response.read(),data)
   self.assertIn('attachment;',response.headers['Content-Disposition'])
   self.assertEqual(response.headers['Content-Type'],'text/markdown; charset=utf-8')

class MoreBlocks(unittest.TestCase):
 def test_BLOCK_09_unclosed_readonly_append(self):
  for source in ['```python\nnot closed','<!-- not closed']:
   doc=BlockDocument(source)
   self.assertEqual(''.join(b.raw for b in doc.blocks),source)
   with self.assertRaises(ValueError):doc.append('text')
  closed=BlockDocument('```py\ncode\n```\n')
  appended=closed.append('tasks');self.assertEqual(BlockDocument(appended).blocks[-1].kind,'tasks')
