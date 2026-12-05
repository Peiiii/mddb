import concurrent.futures
import csv
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch
from mddb import markdown, sql, values, view
from mddb.namespace import Namespace
from mddb.storage import Snapshot, ConflictError

ROOT=Path(__file__).resolve().parents[1]
DOC='''---
status: DRAFT # retain comment
owner:
  name: Pei
---
前文必须保留。
<!-- mddb:section name=summary -->
待复核。
<!-- /mddb:section -->
<!-- mddb:object name=goals format=json -->
```json
{"limits":{"target_ms":300},"array":[1,2]}
```
<!-- mddb:table name=tasks pk=id schema="id:int,owner_id:int,status:text" -->
| id | owner_id | status |
| --- | --- | --- |
| 1 | 7 | TODO |
| 2 | 7 | DONE |
<!-- mddb:table name=owners pk=id -->
| id | name |
| --- | --- |
| 7 | 小林 |
<!-- mddb:list name=signoff -->
- [ ] 评审通过
后文必须保留。'''
class Core(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name); self.file=self.root/'work.md'; self.file.write_text(DOC)
    def cli(self,*args,ok=True):
        p=subprocess.run([str(ROOT/'bin/mddb'),*args],capture_output=True,text=True)
        self.assertEqual(p.returncode,0 if ok else 1,p.stderr); return p.stdout
    def test_CORE_01_names_fences_aliases(self):
        text='# Same\n| x |\n| --- |\n| 1 |\n\n# Same\n| x |\n| --- |\n| 2 |\n\n```md\n| fake |\n| --- |\n| 3 |\n```\n<!--\n| fake |\n| --- |\n-->\n'
        self.assertEqual([t.name for t in markdown.parse(text)],['Same_1','Same_2'])
        single='<!-- mddb:table name=hello pk=id -->\n| id |\n| --- |\n| 1 |\n'
        self.assertEqual(sql.query(single,'sample.md','select * from hello JOIN t USING(id) JOIN sample USING(id)')[1],[(1,)])
        self.assertEqual(markdown.parse('\n\n'+single)[0].name,'hello')
        self.assertEqual(markdown.parse('~~~md\n| hidden |\n| --- |\n| 9 |\n~~~\n'),[])
        self.assertEqual(markdown.parse('    | hidden |\n    | --- |\n'),[])
    def test_CORE_02_types_roundtrip(self):
        special=[' leading ','\t边缘\t','a|b','literal <br> &#32; &#9;','a\\b','a\nb','\\|','尾部\\']
        for value in special:
            self.assertEqual(markdown.decode(markdown.split('| '+markdown.encode(value)+' |')[0]),value)
        text='| id | flag | huge | empty |\n| --- | --- | --- | --- |\n| 1 | TRUE | 9223372036854775808 | |\n| 2 | false | 9223372036854775809 |\n'
        t=markdown.parse(text)[0]
        self.assertEqual([c.kind for c in t.columns],['INTEGER','BOOLEAN','TEXT','TEXT']); self.assertEqual(t.rows[0],[1,True,'9223372036854775808',None])
        for bad in ['| 1 | 1 | TODO |\n| 1 | 7 | DONE |','| no | 7 | TODO |']:
            text=DOC[:DOC.index('| 1 |')]+bad+'\n'
            with self.assertRaises(ValueError): markdown.parse(text)
        for value in [b'blob',float('inf'),'a\0b']:
            with self.assertRaises(ValueError): markdown.encode(value)
    def test_CORE_03_SQL_and_cli(self):
        query="SELECT t.id,o.name FROM tasks t JOIN owners o ON o.id=t.owner_id WHERE status='TODO'"
        self.assertEqual(json.loads(self.cli('query',str(self.file),query,'--format','json')),[{'id':1,'name':'小林'}])
        for fmt in ['table','md','csv']: self.assertIn('小林',self.cli('query',str(self.file),query,'--format',fmt))
        self.assertEqual(sql.query(DOC,'work.md','WITH a AS (SELECT * FROM tasks) SELECT count(*) FROM a')[1],[(2,)])
        for statement in ["INSERT INTO tasks VALUES(1,7,'NEW') ON CONFLICT(id) DO UPDATE SET status=excluded.status",'ALTER TABLE tasks ADD COLUMN rank INTEGER DEFAULT 3','DELETE FROM tasks WHERE id=2']:
            self.cli('exec',str(self.file),statement)
        data=json.loads(self.cli('dump',str(self.file)))
        self.assertEqual(data['tables']['tasks']['rows'],[{'id':1,'owner_id':7,'status':'NEW','rank':3}])
        source=self.file.read_bytes()
        for statement in ['UPDATE tasks SET status=\'X\'','ATTACH DATABASE \'/tmp/no\' AS p','PRAGMA user_version','SELECT load_extension(\'bad\')','SELECT 1; SELECT 2']:
            self.cli('query',str(self.file),statement,ok=False)
        for statement in ['DROP TABLE tasks','ALTER TABLE tasks RENAME TO other','UPDATE tasks SET status=\'X\'; DELETE FROM owners']:
            self.cli('exec',str(self.file),statement,ok=False)
        self.assertEqual(source,self.file.read_bytes())
    def test_CORE_04_byte_ranges(self):
        self.file.write_bytes(('\ufeff'+DOC.replace('\n','\r\n')).encode())
        for command,args in [('exec',["UPDATE tasks SET status='DONE' WHERE id=1"]),('set',['meta.status','READY']),('list',['signoff','评审通过'])]:
            before=self.file.read_bytes(); snap=Snapshot.read(self.file)
            if command=='list': cli=['list','check',str(self.file),*args]
            else: cli=[command,str(self.file),*args]
            self.cli(*cli,'--dry-run'); self.assertEqual(self.file.read_bytes(),before)
            if command=='exec': t=markdown.parse(snap.text)[0]; start,end=t.start,t.end
            elif command=='set': start=snap.text.index('DRAFT'); end=start+5
            else: start=snap.text.index('- [ ]')+3; end=start+1
            self.cli(*cli); after=Snapshot.read(self.file).text
            self.assertTrue(after.startswith(snap.text[:start])); self.assertTrue(after.endswith(snap.text[end:])); self.assertTrue(self.file.read_bytes().startswith(b'\xef\xbb\xbf')); self.assertFalse(after.endswith('\n'))
    def test_CORE_05_conflicts_failures(self):
        snap=Snapshot.read(self.file); other=Snapshot.read(self.file); snap.commit(DOC+'\nnew')
        with self.assertRaises(ConflictError): other.commit(DOC+'\nold')
        self.assertTrue(self.file.read_text().endswith('new'))
        snap=Snapshot.read(self.file)
        with patch('mddb.storage.os.replace',side_effect=OSError('injected')):
            with self.assertRaises(OSError): snap.commit(snap.text+'x')
        self.assertFalse(list(self.root.glob('.mddb-*')))
        barrier=threading.Barrier(2); snaps=[Snapshot.read(self.file),Snapshot.read(self.file)]
        def write(i):
            barrier.wait()
            try: snaps[i].commit(snaps[i].text+str(i)); return True
            except ConflictError: return False
        with concurrent.futures.ThreadPoolExecutor(2) as pool: self.assertEqual(sum(pool.map(write,[0,1])),1)
        snap=Snapshot.read(self.file); original_replace=os.fsync
        def external(fd): original_replace(fd); self.file.write_text('external newest')
        with patch('mddb.storage.os.fsync',side_effect=external):
            with self.assertRaises(ConflictError): snap.commit(snap.text+'change')
        self.assertEqual(self.file.read_text(),'external newest'); self.assertFalse(list(self.root.glob('.mddb-*')))
    def test_CORE_06_namespaces(self):
        ns=Namespace(DOC,'work.md'); self.assertEqual(ns.get('meta.owner.name'),'Pei')
        updated=ns.set('meta.owner.name','Other'); self.assertIn('status: DRAFT # retain comment',updated); self.assertEqual(Namespace(updated).get('meta.owner.name'),'Other')
        updated=ns.set('objects.goals.array.1',99); self.assertEqual(Namespace(updated).get('objects.goals.array.1'),99)
        self.assertEqual(Namespace(Namespace('No metadata').set('meta.owner.name','Pei')).meta,{'owner':{'name':'Pei'}})
        for path,value in [('objects.goals.array.9',1),('objects.goals.limits.target_ms.foo',2),('sections.summary','<!-- /mddb:section -->')]:
            with self.assertRaises(ValueError): ns.set(path,value)
        with self.assertRaises(ValueError): Namespace(DOC.replace('- [ ] 评审通过','- [ ] 评审通过\n- [x] 评审通过')).list_edit('signoff','check','评审通过')
        y='<!-- mddb:object name=config format=yaml -->\n```yaml\nowner:\n  name: Pei # retained\n  active: true\nitems: [1, 2]\n```\n'
        n=Namespace(y); self.assertEqual(n.get('objects.config.owner.active'),True)
        new=n.set('objects.config.owner.name','X'); self.assertIn('# retained',new); self.assertEqual(Namespace(new).get('objects.config.items.0'),1)
        for invalid in ['x: 1\nx: 2','- a','x: |\n  hi','x: &ref hi','x:\n   y: 1\n z: 2']:
            with self.assertRaises(ValueError,msg=invalid): Namespace(y.replace('owner:\n  name: Pei # retained\n  active: true\nitems: [1, 2]',invalid))
        bad=DOC.replace('{"limits":{"target_ms":300},"array":[1,2]}','{bad}')
        self.assertEqual(len(sql.query(bad,'work.md','select * from tasks')[1]),2)
    def test_edge_cases_review(self):
        source='\ufeff| id |\n| --- |\n| 1 |'
        changed=sql.execute(source,'single.md','UPDATE t SET id=2')
        self.assertTrue(changed.startswith('\ufeff')); self.assertFalse(changed.endswith('\n')); self.assertEqual(markdown.parse(changed)[0].rows,[[2]])
        names,rows=sql.query(DOC,'work.md','select 1 as a, 2 as a, 3 as a_1, 4 as a')
        self.assertEqual(names,['a','a_2','a_1','a_3'])
        source='<!-- mddb:table name=data pk=id -->\n| id | label |\n| --- | --- |\n| 1 | x |\n'
        for statement in ["WITH x AS (SELECT 1) UPDATE /*target*/ data SET label='new' WHERE id IN (SELECT * FROM x)","UPDATE main.data SET label='y'"]:
            source=sql.execute(source,'single.md',statement)
        self.assertEqual(markdown.parse(source)[0].rows,[[1,'y']])
        from mddb import yaml
        for invalid in ['a: 1\n  b: 2','a:\n  b: 1\n   c: 2','a: [NaN]','a: !tag x']:
            with self.assertRaises(ValueError): yaml.parse(invalid)
        self.assertEqual(yaml.parse('a:\n  b:\n    c: true\n  d: 2\ne: 3')[0],{'a':{'b':{'c':True},'d':2},'e':3})
