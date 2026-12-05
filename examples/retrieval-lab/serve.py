#!/usr/bin/env python3
"""Finite, loopback-only application actions over the generic engine."""
import argparse
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[2]
engine_root=ROOT
if __name__=='__main__':
    bootstrap=argparse.ArgumentParser(add_help=False); bootstrap.add_argument('--mddb',type=Path)
    selected,_=bootstrap.parse_known_args()
    if selected.mddb:
        engine_root=selected.mddb.resolve()
        if engine_root.is_file(): engine_root=engine_root.parent.parent
        if not (engine_root/'mddb/__init__.py').is_file(): bootstrap.error('--mddb must identify an engine root or its bin/mddb')
sys.path.insert(0,str(engine_root))
from mddb import sql, values, view
from mddb.namespace import Namespace
from mddb.storage import Snapshot, ConflictError

def integer(value,low,high,name):
    if type(value) is not int or not low<=value<=high: raise ValueError(f'{name} must be an integer in {low}..{high}')
    return value

def validate(data):
    gates=data['objects']['gates']
    for key,high in [('min_score',100),('pass_rate',100),('p95_ms',10000)]: integer(gates[key],1 if key=='p95_ms' else 0,high,key)
    rows=data['tables']['cases']['rows']
    for row in rows:
        integer(row['id'],1,1000000,'id')
        for k in ('category','question','expected'):
            if not isinstance(row[k],str) or not row[k].strip(): raise ValueError(k+' must be nonempty text')
        for k,low,high in [('baseline_score',0,100),('baseline_ms',1,10000)]: integer(row[k],low,high,k)
        if (row['score'] is None)!=(row['ms'] is None): raise ValueError('candidate score and ms must both be present or absent')
        if row['score'] is not None:
            integer(row['score'],0,100,'score'); integer(row['ms'],1,10000,'ms')
    if 'review' not in data['sections'] or 'signoff' not in data['lists']: raise ValueError('missing review/signoff')
    return data

def payload(snap):
    return {'data':validate(Namespace(snap.text,snap.path.name).dump()),'source':snap.text,'revision':snap.revision}

def change(snap,body):
    if not isinstance(body,dict): raise ValueError('JSON object required')
    if not re.fullmatch('[0-9a-f]{64}',body.get('revision','')): raise ValueError('revision must be a lowercase SHA-256')
    if snap.revision!=body['revision']: raise ConflictError('文件已变化；关闭表单，重新读取后再应用')
    ns=Namespace(snap.text,snap.path.name); data=validate(ns.dump()); action=body.get('action')
    fields={'case':{'id','score','ms'},'gates':{'min_score','pass_rate','p95_ms'},'check':{'index','done'},'review':{'summary'}}
    if action not in fields or set(body)!=fields[action]|{'action','revision'}: raise ValueError('unknown action or unexpected/missing fields')
    if action=='case':
        ident=integer(body['id'],1,1000000,'id'); score=integer(body['score'],0,100,'score'); ms=integer(body['ms'],1,10000,'ms')
        if not any(r['id']==ident for r in data['tables']['cases']['rows']): raise ValueError('unknown case')
        candidate=sql.execute(snap.text,snap.path.name,f'UPDATE cases SET score={score}, ms={ms} WHERE id={ident}')
    elif action=='gates':
        updated=dict(data['objects']['gates'])
        for k in fields[action]: updated[k]=integer(body[k],1 if k=='p95_ms' else 0,10000 if k=='p95_ms' else 100,k)
        candidate=ns.set('objects.gates',updated)
    elif action=='check':
        tasks=data['lists']['signoff']; index=integer(body['index'],0,len(tasks)-1,'index')
        if type(body['done']) is not bool: raise ValueError('done must be boolean')
        candidate=ns.list_edit('signoff','check' if body['done'] else 'uncheck',tasks[index]['text'])
    else:
        summary=body['summary']
        if not isinstance(summary,str) or not 1<=len(summary.strip())<=500 or '<!--' in summary or '-->' in summary: raise ValueError('review must be 1–500 characters without HTML comments')
        candidate=ns.set('sections.review',summary.strip())
    validate(Namespace(candidate,snap.path.name).dump())
    return candidate

class Handler(view.PreviewHandler):
    def do_GET(self):
        if self.path=='/api/data':
            try: self.send(200,payload(Snapshot.read(self.server.source)))
            except (ValueError,OSError,KeyError,TypeError) as error: self.send(422,{'error':str(error)})
        else: super().do_GET()
    def do_POST(self):
        if self.path not in ('/api/preview','/api/save'): self.send(404,{'error':'not found'}); return
        origin=self.headers.get('Origin')
        address,port=self.server.server_address
        if origin and origin!=f'http://{address}:{port}': self.send(403,{'error':'cross-origin request refused'}); return
        if self.headers.get_content_type()!='application/json': self.send(415,{'error':'Content-Type must be application/json'}); return
        try:
            length=int(self.headers.get('Content-Length','-1'))
            if not 0<=length<=8192: raise ValueError('body must be at most 8192 bytes')
            body=values.loads(self.rfile.read(length).decode('utf-8'))
            snap=Snapshot.read(self.server.source); candidate=change(snap,body); diff=snap.diff(candidate)
            if self.path=='/api/preview': self.send(200,{'diff':diff})
            else:
                snap.commit(candidate)
                saved=Snapshot(snap.path,candidate.encode('utf-8'),candidate)
                self.send(200,dict(payload(saved),diff=diff))
        except ConflictError as error: self.send(409,{'error':str(error)})
        except (ValueError,OSError,KeyError,TypeError,IndexError) as error: self.send(422,{'error':str(error)})

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--port',type=int,default=8769); parser.add_argument('--host',default='127.0.0.1')
    parser.add_argument('--file',default=str(Path(__file__).with_name('evaluation.md'))); parser.add_argument('--mddb',type=Path)
    args=parser.parse_args()
    if not ipaddress.ip_address(args.host).is_loopback: parser.error('writable service must bind loopback')
    view.run(view.server(args.file,Path(__file__).with_name('index.html'),args.host,args.port,Handler))
if __name__=='__main__': main()
