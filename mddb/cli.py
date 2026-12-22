import argparse
import csv
import io
import json
import sqlite3
import sys
from . import markdown, sql, values, view
from .namespace import Namespace
from .storage import Snapshot
from . import __version__

def result(names,rows,fmt):
    if fmt=='json': return values.dumps([dict(zip(names,r)) for r in rows])+'\n'
    if fmt=='csv':
        output=io.StringIO(); writer=csv.writer(output); writer.writerow(names); writer.writerows(rows); return output.getvalue()
    display=[['' if v is None else str(v) for v in r] for r in rows]
    if fmt=='md': return '| '+' | '.join(names)+' |\n| '+' | '.join('---' for _ in names)+' |\n'+''.join('| '+' | '.join(markdown.encode(v) for v in r)+' |\n' for r in display)
    widths=[max(len(str(n)),*(len(r[i]) for r in display)) for i,n in enumerate(names)]
    return '\n'.join('  '.join(v.ljust(w) for v,w in zip(r,widths)) for r in [names]+display)+'\n'

def parser():
    p=argparse.ArgumentParser(prog='mddb', description='Query and edit Markdown in place.'); p.add_argument('--version', action='version', version=__version__); commands=p.add_subparsers(dest='command',required=True)
    from . import views
    views.configure(commands)
    web=commands.add_parser('workspace', help='Open the local Markdown workspace')
    web.add_argument('--directory', required=True); web.add_argument('--port', type=int, default=8772); web.add_argument('--seed', action='store_true', help='Copy missing example documents')
    skill=commands.add_parser('skill', help='Locate or install the bundled Agent Skill')
    skill.add_argument('action', choices=['path','install']); skill.add_argument('--target', help='Parent skill directory, e.g. .agents/skills')
    init=commands.add_parser('init', help='Create a starter Markdown database without overwriting files'); init.add_argument('file')
    for name in ('tables','query','exec','inspect','get','set','dump','render','serve','list'):
        sub=commands.add_parser(name)
        if name=='list': sub.add_argument('action',choices=['check','uncheck','add'])
        sub.add_argument('file')
        if name in ('query','exec'): sub.add_argument('sql')
        if name in ('get','set'): sub.add_argument('path')
        if name=='set': sub.add_argument('value'); sub.add_argument('--json',action='store_true')
        if name=='list': sub.add_argument('name'); sub.add_argument('text'); sub.add_argument('--done',action='store_true')
        if name in ('exec','set','list'): sub.add_argument('--dry-run',action='store_true')
        if name in ('query','inspect','get','dump'):
            choices={'query':['table','json','csv','md'],'inspect':['table','json'],'get':['raw','json'],'dump':['json']}[name]
            sub.add_argument('--format',choices=choices,default=choices[0])
        if name in ('render','serve'):
            sub.add_argument('--template', help='Trusted HTML template')
            sub.add_argument('--view', help='attention, a view directory or a contract JSON file')
            sub.add_argument('--bind', help='Field mapping JSON file or zh for attention')
        if name=='render': sub.add_argument('-o','--output',required=True)
        if name=='serve': sub.add_argument('--host',default='127.0.0.1'); sub.add_argument('--port',type=int,default=8765)
    return p

def main(argv=None):
    args=parser().parse_args(argv)
    try:
        if args.command=='init':
            from pathlib import Path
            from .storage import create_file
            create_file(args.file, Path(__file__).with_name('assets').joinpath('quickstart.md').read_text(encoding='utf-8')); print(args.file); return 0
        if args.command=='workspace':
            from . import workspace
            if args.seed: workspace.seed(args.directory)
            view.run(workspace.server(args.directory,args.port)); return 0
        if args.command == 'views':
            from . import views
            return views.run(args)
        if args.command=='skill':
            from .skill import install, source
            if args.action=='path': print(source())
            elif not args.target: raise ValueError('skill install requires --target DIRECTORY')
            else: print(install(args.target))
            return 0
        if args.command in ('render', 'serve'):
            from .projection import Projection
            if args.bind and not args.view:
                raise ValueError('--bind requires --view')
            projection = Projection(args.view, args.bind) if args.view else None
            if not projection and not args.template:
                raise ValueError('specify --view or --template')
            template = args.template or projection.template
            if args.command == 'render':
                view.export(args.file, template, args.output, projection=projection)
            else:
                if projection and args.host != '127.0.0.1':
                    raise ValueError('views require loopback 127.0.0.1')
                view.run(view.server(args.file, template, args.host, args.port, projection=projection))
            return 0
        snap=Snapshot.read(args.file); command=args.command
        if command=='tables':
            tables=markdown.parse(snap.text)
            sys.stdout.write(result(['name','source','rows','columns'],[[t.name,t.source,len(t.rows),', '.join(c.name+':'+c.kind for c in t.columns)] for t in tables],'table'))
        elif command=='query': sys.stdout.write(result(*sql.query(snap.text,snap.path.name,args.sql),args.format))
        elif command=='exec':
            candidate=sql.execute(snap.text,snap.path.name,args.sql)
            if args.dry_run: sys.stdout.write(snap.diff(candidate))
            else: snap.commit(candidate)
        else:
            ns=Namespace(snap.text,snap.path.name)
            if command=='dump': print(values.dumps(ns.dump()))
            elif command=='get':
                value=ns.get(args.path)
                sys.stdout.write((value if args.format=='raw' and isinstance(value,str) else values.dumps(value))+'\n')
            elif command=='inspect':
                entries=[]
                def meta(v,prefix):
                    for k,item in v.items():
                        entries.append({'path':prefix+k,'kind':'meta','detail':type(item).__name__})
                        if isinstance(item,dict): meta(item,prefix+k+'.')
                meta(ns.meta,'meta.')
                for k,v in ns.sections.items(): entries.append({'path':'sections.'+k,'kind':'section','detail':str(len(v.splitlines()))+' lines'})
                for k,v in ns.objects.items(): entries.append({'path':'objects.'+k,'kind':'object','detail':ns.formats[k]})
                for t in ns.tables: entries.append({'path':'tables.'+t.name,'kind':'table','detail':f'{len(t.rows)} rows, {len(t.columns)} columns'})
                for k,v in ns.lists.items(): entries.append({'path':'lists.'+k,'kind':'list','detail':f'{sum(x["done"] for x in v)}/{len(v)}'})
                print(values.dumps(entries)) if args.format=='json' else sys.stdout.write(result(['path','kind','detail'],[list(e.values()) for e in entries],'table'))
            else:
                candidate=ns.set(args.path,values.loads(args.value) if args.json else args.value) if command=='set' else ns.list_edit(args.name,args.action,args.text,args.done)
                if args.dry_run: sys.stdout.write(snap.diff(candidate))
                else: snap.commit(candidate)
        return 0
    except (ValueError,OSError,sqlite3.Error,KeyError,IndexError,TypeError) as error:
        print('mddb: '+str(error),file=sys.stderr); return 1

if __name__=='__main__': sys.exit(main())
