import hashlib
import importlib.util
import json
import math
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from mddb import view
from mddb.namespace import Namespace
from mddb.storage import Snapshot
from test_core import DOC,ROOT
spec=importlib.util.spec_from_file_location('lab',ROOT/'examples/retrieval-lab/serve.py'); lab=importlib.util.module_from_spec(spec); spec.loader.exec_module(lab)
class HTTP(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name); self.file=self.root/'data.md'; self.file.write_text(DOC); self.template=self.root/'template.html'; self.template.write_text('<p>保留</p><script id="mddb-data" type="application/json"></script>')
    def start(self,handler=view.PreviewHandler):
        self.server=view.server(self.file,self.template,port=0,handler=handler); self.url='http://127.0.0.1:'+str(self.server.server_port)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True); self.thread.start()
        def close(): self.server.shutdown(); self.server.server_close(); self.thread.join()
        self.addCleanup(close)
    def request(self,path='/api/data',body=None,headers=None):
        headers=headers or {}
        if body is not None: headers.setdefault('Content-Type','application/json')
        req=Request(self.url+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
        try:
            with urlopen(req) as response: return response.status,json.loads(response.read()),response.headers
        except HTTPError as e:
            with e: return e.code,json.loads(e.read()),e.headers
    def test_VIEW_01_template_safety(self):
        template=self.template.read_text(); data={'x':'</script><script>alert(1)</script>&\u2028\u2029'}
        rendered=view.render(template,data)
        self.assertEqual(rendered.count('</script>'),1); self.assertEqual(json.loads(rendered.split('application/json">')[1].split('</script>')[0]),data)
        for bad in ['',template+template,template.replace('application/json','text/plain'),template.replace('</script>',''),'<script id="mddb-data" type="application/json"/>']:
            with self.assertRaises(ValueError): view.render(bad,data)
        for output in (self.file,self.template):
            with self.assertRaises(ValueError): view.export(self.file,self.template,output)
        alias=self.root/'alias.html'; alias.hardlink_to(self.file)
        with self.assertRaises(ValueError): view.export(self.file,self.template,alias)
        first=self.root/'before.html'; second=self.root/'after.html'; view.export(self.file,self.template,first)
        s=Snapshot.read(self.file); s.commit(Namespace(s.text).set('meta.status','READY')); view.export(self.file,self.template,second)
        self.assertIn('DRAFT',first.read_text()); self.assertIn('READY',second.read_text()); self.assertEqual(first.read_text().split('<script')[0],second.read_text().split('<script')[0])
    def test_VIEW_02_online_recovery(self):
        self.start(); status,data,headers=self.request(); self.assertEqual((status,data['meta']['status']),(200,'DRAFT')); self.assertEqual(headers['Cache-Control'],'no-store'); self.assertEqual(headers['X-Content-Type-Options'],'nosniff')
        self.file.write_text(DOC.replace('DRAFT','READY')); self.assertEqual(self.request()[1]['meta']['status'],'READY')
        self.file.write_bytes(b'\xff'); self.assertEqual(self.request()[0],422)
        self.file.write_text(DOC); self.assertEqual(self.request()[0],200); self.assertEqual(self.request('/bad')[0],404); self.assertEqual(self.request('/api/save',{})[0],405)
    def test_VIEW_03_loopback_startup_without_reverse_dns(self):
        with patch('socket.getfqdn', side_effect=AssertionError('A loopback service must not require reverse DNS')):
            self.start()
            self.assertEqual(self.request()[0],200)
    def setup_lab(self):
        self.file.write_bytes((ROOT/'examples/retrieval-lab/evaluation.md').read_bytes()); self.start(lab.Handler)
    def action(self,body,save=True,revision=None):
        revision=revision or self.request()[1]['revision']; return self.request('/api/save' if save else '/api/preview',dict(body,revision=revision))
    def metrics(self):
        d=self.request()[1]['data']; r=d['tables']['cases']['rows']; tested=[x for x in r if x['score'] is not None]; times=sorted(x['ms'] for x in tested)
        return len(tested),round(100*sum(x['score']>=d['objects']['gates']['min_score'] for x in tested)/len(tested),1),times[math.ceil(.95*len(times))-1],sum(x['done'] for x in d['lists']['signoff'])
    def test_LAB_01_full_acceptance(self):
        self.setup_lab(); self.assertEqual(self.metrics(),(15,86.7,418,2)); before=self.file.read_bytes(); a={'action':'case','id':12,'score':94,'ms':268}
        self.assertIn('268',self.action(a,False)[1]['diff']); self.assertEqual(before,self.file.read_bytes()); self.assertEqual(self.action(a)[0],200); self.assertEqual(self.metrics()[0],16)
        self.assertEqual(self.action(dict(a,id=4))[0],200); self.assertEqual(self.metrics(),(16,93.8,330,2))
        for index in (2,3): self.assertEqual(self.action({'action':'check','index':index,'done':True})[0],200)
        self.assertEqual(self.metrics(),(16,93.8,330,4))
    def test_LAB_02_conflicts_validation(self):
        self.setup_lab(); old=self.request()[1]['revision']; snap=Snapshot.read(self.file); snap.commit(Namespace(snap.text).set('meta.suite','CLI new version'))
        a={'action':'case','id':12,'score':94,'ms':268}; self.assertEqual(self.action(a,revision=old)[0],409)
        self.assertEqual(self.action(dict(a,score=101))[0],422); self.assertEqual(self.action(dict(a,score=True))[0],422)
        fresh=self.request()[1]['revision']; self.assertEqual(self.request('/api/save',dict(a,revision=fresh),{'Origin':'https://evil.test'})[0],403)
        self.assertEqual(self.request('/api/save',dict(a,revision=fresh),{'Content-Type':'text/plain'})[0],415)
        self.assertEqual(self.action(dict(a,sql='DROP TABLE cases'))[0],422)
        self.assertEqual(self.action({'action':'check','index':0,'done':True})[1]['diff'],''); self.assertEqual(self.request()[1]['revision'],fresh)
        self.assertEqual(self.request()[1]['data']['meta']['suite'],'CLI new version')
        self.assertEqual(self.request('/api/save',{'x':'a'*9000})[0],422)
