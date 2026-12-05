import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from mddb.blocks import BlockDocument
from test_blocks import workspace
class Managed(unittest.TestCase):
 def test_item_crud_body_bytes_and_empty(self):
  source='\ufeff# Before\r\n\r\n- First\r\n- [ ] Second\r\n\r\nAfter\r\n';d=BlockDocument(source);b=next(b for b in d.blocks if b.kind=='list')
  changed=d.list_change(b.id,'item_set',index=0,title='Memo',body='First paragraph\n\nSecond paragraph',done=None);p=BlockDocument(changed);self.assertEqual(p.find(b.id).data['items'][0]['body'],'First paragraph\n\nSecond paragraph');self.assertTrue(changed.startswith(source[:b.start]));self.assertTrue(changed.endswith(source[b.end:]))
  changed=p.list_change(b.id,'item_add',title='Added task',body='Details',done=False);p=BlockDocument(changed);self.assertEqual(len(p.find(b.id).data['items']),3)
  for _ in range(3):changed=BlockDocument(changed).list_change(b.id,'item_delete',index=0)
  p=BlockDocument(changed);self.assertEqual(p.find(b.id).data['items'],[]);self.assertIn('empty-list',changed)
  restored=p.list_change(b.id,'item_add',title='Reborn',body='',done=True);self.assertTrue(BlockDocument(restored).find(b.id).data['items'][0]['done'])
  with self.assertRaises(ValueError):BlockDocument(restored).list_change(b.id,'item_set',index=0,title='[ ] changed type',body='',done=None)
 def test_stable_anchor_preserves_table_schema(self):
  text='# Doc\n\n<!-- mddb:table name=things pk=id -->\n| id | title |\n| --- | --- |\n| 1 | One |\n\n- Note\n'
  d=BlockDocument(text);registered,ids=d.register();self.assertEqual(len(ids),2)
  from mddb.markdown import parse
  self.assertEqual(parse(registered)[0].pk,'id');self.assertEqual(parse(registered)[0].name,'things')
  new=BlockDocument('# Ahead\n\n'+registered);self.assertEqual([b.data['resource_id'] for b in new.blocks if 'resource_id'in b.data],ids)
  repeated,again=BlockDocument(registered).register();self.assertEqual(repeated,registered);self.assertEqual(again,ids)
class ResourceHTTP(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name);self.file=self.root/'doc.md';self.file.write_text('# List\n\n- One\n\n# Table\n\n| id | state |\n| --- | --- |\n| 1 | open |\n');self.server=workspace.server(self.root,0);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.url=f'http://127.0.0.1:{self.server.server_port}'
  def close():self.server.shutdown();self.server.server_close();self.thread.join()
  self.addCleanup(close)
 def call(self,path,body=None):
  req=Request(self.url+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json'})
  try:
   with urlopen(req) as r:return r.status,json.load(r)
  except HTTPError as e:
   with e:return e.code,json.load(e)
 def test_api_discovery_registration_stable_get_and_write(self):
  p=self.call('/api/document?name=doc.md')[1];before=self.file.read_bytes();self.assertEqual(self.call('/api/resources')[1]['resources'],[]);self.assertEqual(before,self.file.read_bytes())
  status,p=self.call('/api/resources',{'file':'doc.md','revision':p['revision']});self.assertEqual(status,200);self.assertEqual(len(p['resources']),2)
  list_resource=next(r for r in p['resources'] if r['kind']=='list');api=list_resource['api_url'];state=self.call(api)[1];self.assertEqual(len(state['document']['blocks']),1);self.assertNotIn('# Table',state['source'])
  action={'action':'item_add','revision':state['revision'],'title':'Agent memo','body':'Line one\nLine two','done':None};original=self.file.read_bytes();self.assertEqual(self.call(api+'/preview',action)[0],200);self.assertEqual(original,self.file.read_bytes())
  status,p=self.call(api,action);self.assertEqual(status,200);self.assertEqual(p['document']['blocks'][0]['items'][-1]['body'],'Line one\nLine two');self.assertEqual(self.call(api,action)[0],409)
  self.file.write_text('# New content before\n\n'+self.file.read_text());fresh=self.call(api)[1];self.assertEqual(fresh['resource']['id'],list_resource['id']);self.assertEqual(fresh['document']['blocks'][0]['items'][-1]['text'],'Agent memo')
  self.assertEqual(self.call(api,{'action':'item_set','revision':fresh['revision'],'index':0,'title':'Edited','body':'','done':False})[0],200)
  fresh=self.call(api)[1];self.assertEqual(self.call(api,{'action':'item_delete','revision':fresh['revision'],'index':1})[0],200)
  table_resource=next(r for r in self.call('/api/resources')[1]['resources'] if r['kind']=='table');state=self.call(table_resource['api_url'])[1];self.assertEqual(self.call(table_resource['api_url'],{'action':'row_add','revision':state['revision'],'values':[2,'done']})[0],200)
 def test_resource_scope_and_empty_identity(self):
  state=self.call('/api/document?name=doc.md')[1];p=self.call('/api/resources',{'file':'doc.md','revision':state['revision']})[1];api=next(r['api_url'] for r in p['resources'] if r['kind']=='list');state=self.call(api)[1]
  self.assertEqual(self.call(api,{'action':'edit','revision':state['revision'],'content':'removed into text'})[0],422)
  self.assertEqual(self.call(api,{'action':'item_delete','revision':state['revision'],'index':0})[0],200);state=self.call(api)[1];self.assertEqual(state['document']['blocks'][0]['items'],[])
  self.assertEqual(self.call(api,{'action':'item_add','revision':state['revision'],'title':'Again','body':'','done':None,'file':'other.md'})[0],422)
  original=self.file.read_bytes();(self.root/'copy.md').write_bytes(original)
  self.assertEqual(self.call('/api/resources',{'file':'doc.md','revision':state['revision']})[0],422);self.assertEqual(self.file.read_bytes(),original)
 def test_prompt_is_type_specific_and_readonly(self):
  state=self.call('/api/document?name=doc.md')[1];p=self.call('/api/resources',{'file':'doc.md','revision':state['revision']})[1];before=self.file.read_bytes()
  for resource in p['resources']:
   status,generated=self.call(resource['api_url']+'/prompt');self.assertEqual(status,200);text=generated['prompt'];self.assertIn(resource['id'],text);self.assertIn('409',text);self.assertIn('/preview',text);self.assertIn('先 GET',text);self.assertNotIn('action":"edit',text)
   if resource['kind']=='table':self.assertIn('row_add',text);self.assertNotIn('item_add',text);self.assertIn('表格（字段与记录）',text)
   else:self.assertIn('item_add',text);self.assertNotIn('row_add',text);self.assertIn('条目集合',text)
  self.assertEqual(self.file.read_bytes(),before)
  list_api=next(r['api_url'] for r in p['resources'] if r['kind']=='list');current=self.call(list_api)[1]
  status,updated=self.call(list_api,{'action':'item_set','revision':current['revision'],'index':0,'title':'One','body':'','done':False});self.assertEqual(status,200)
  before_task_prompt=self.file.read_bytes();generated=self.call(list_api+'/prompt')[1];self.assertEqual(generated['kind'],'tasks');self.assertIn('新增待办默认 done=false',generated['prompt']);self.assertNotIn('row_add',generated['prompt']);self.assertEqual(self.file.read_bytes(),before_task_prompt)
  status,restored=self.call(list_api,{'action':'item_set','revision':updated['revision'],'index':0,'title':'One','body':'','done':None});self.assertEqual(status,200);self.assertEqual(self.file.read_bytes(),before)
  api=next(r['api_url'] for r in p['resources'] if r['kind']=='list');current=self.call(api)[1]
  self.assertEqual(self.call(api,{'action':'row_add','revision':current['revision'],'values':[1,'bad']})[0],422)
  api=next(r['api_url'] for r in p['resources'] if r['kind']=='table');current=self.call(api)[1]
  self.assertEqual(self.call(api,{'action':'item_add','revision':current['revision'],'title':'bad','body':'','done':None})[0],422)
  self.assertEqual(self.file.read_bytes(),before)
