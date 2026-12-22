import copy
import re
from pathlib import Path
from . import markdown, values, yaml
from .storage import Edit

class Namespace:
    def __init__(self, text, filename='document.md'):
        self.source=text; self.filename=Path(filename).name
        self.meta={}; self.sections={}; self.objects={}; self.lists={}
        self.ranges={}; self.formats={}; self.tasks={}
        self.front=None
        ls,active=markdown.visible(text)
        begin=1 if text.startswith('\ufeff') else 0
        if ls and ls[0].text.lstrip('\ufeff')=='---':
            end=next((i for i in range(1,len(ls)) if ls[i].text=='---'),None)
            if end is not None:
                self.front=(ls[0].end,ls[end].start)
                self.meta=yaml.parse(text[self.front[0]:self.front[1]])[0]
                active[:end+1]=[False]*(end+1)
        i=0
        while i<len(ls):
            m=re.fullmatch(r' {0,3}<!--\s*mddb:(section|object|list)\s+(.+?)\s*-->\s*',ls[i].text)
            if not active[i] or not m: i+=1; continue
            kind=m[1]; a=markdown.attributes(m[2],{'name','format'} if kind=='object' else {'name'}); name=a['name']
            target={'section':self.sections,'object':self.objects,'list':self.lists}[kind]
            if name in target: raise ValueError('duplicate '+kind+': '+name)
            start=ls[i].end
            if kind=='section':
                j=next((j for j in range(i+1,len(ls)) if re.fullmatch(r' {0,3}<!--\s*/mddb:section\s*-->\s*',ls[j].text)),None)
                if j is None: raise ValueError('unclosed section: '+name)
                body=text[start:ls[j].start]
                if re.search(r'<!--\s*/?mddb:',body): raise ValueError('nested management boundary: '+name)
                target[name]=body.rstrip('\r\n'); self.ranges[(kind,name)]=(start,ls[j].start); i=j
            elif kind=='object':
                fmt=a.get('format')
                if fmt not in ('json','yaml'): raise ValueError('object format must be json or yaml: '+name)
                if i+1>=len(ls): raise ValueError('missing object fence: '+name)
                f=re.fullmatch(r' {0,3}(`{3,}|~{3,})([^\r\n]*)',ls[i+1].text)
                if not f: raise ValueError('missing object fence: '+name)
                j=next((j for j in range(i+2,len(ls)) if re.fullmatch(r' {0,3}'+re.escape(f[1][0])+r'{'+str(len(f[1]))+r',}\s*',ls[j].text)),None)
                if j is None: raise ValueError('unclosed object fence: '+name)
                start=ls[i+1].end; end=ls[j].start
                try: target[name]=values.loads(text[start:end]) if fmt=='json' else yaml.parse(text[start:end])[0]
                except ValueError as error: raise ValueError('object '+name+': '+str(error)) from error
                self.ranges[(kind,name)]=(start,end); self.formats[name]=fmt; i=j
            else:
                tasks=[]; positions=[]; j=i+1
                while j<len(ls):
                    item=re.fullmatch(r' {0,3}- \[([ xX])\] (.+)',ls[j].text)
                    if not item: break
                    tasks.append({'text':item[2],'done':item[1].lower()=='x'})
                    positions.append(ls[j].start+item.start(1)); j+=1
                target[name]=tasks; self.tasks[name]=positions
                self.ranges[(kind,name)]=(start,ls[j-1].end if j>i+1 else start); i=j-1
            i+=1
        self.tables=markdown.parse(text)

    def inspect(self):
        entries = []

        def add(path, kind, detail):
            entries.append({'path': path, 'kind': kind, 'detail': detail})

        def meta(data, prefix):
            for key, item in data.items():
                add(prefix + key, 'meta', type(item).__name__)
                if isinstance(item, dict):
                    meta(item, prefix + key + '.')

        meta(self.meta, 'meta.')
        for key, section in self.sections.items():
            add('sections.' + key, 'section', f'{len(section.splitlines())} lines')
        for key in self.objects:
            add('objects.' + key, 'object', self.formats[key])
        for table in self.tables:
            add('tables.' + table.name, 'table', f'{len(table.rows)} rows, {len(table.columns)} columns')
        for key, items in self.lists.items():
            add('lists.' + key, 'list', f'{sum(x["done"] for x in items)}/{len(items)}')
        return entries

    def dump(self):
        return {'namespace':self.filename,'meta':self.meta,'sections':self.sections,'objects':self.objects,
                'tables':{t.name:{'columns':[{'name':c.name,'type':c.kind} for c in t.columns],
                                  'rows':[dict(zip([c.name for c in t.columns],r)) for r in t.rows]} for t in self.tables},
                'lists':self.lists}

    def get(self,path):
        return values.get(self.dump(),values.path_parts(path))

    def set(self,path,value):
        values.validate(value)
        parts=values.path_parts(path); root=parts[0]
        nl='\r\n' if '\r\n' in self.source else '\r' if '\r' in self.source else '\n'
        if root=='meta' and len(parts)>1:
            if self.front:
                start,end=self.front
                replacement=yaml.update(self.source[start:end],parts[1:],value)
            else:
                start=end=1 if self.source.startswith('\ufeff') else 0
                data={}; values.put(data,parts[1:],value)
                replacement='---'+nl+yaml.render(data,newline=nl)+'---'+nl
        elif root=='sections' and len(parts)==2 and parts[1] in self.sections:
            if not isinstance(value,str): raise ValueError('section must be a Markdown string')
            if re.search(r'<!--\s*/?mddb:',value): raise ValueError('section cannot change management boundaries')
            start,end=self.ranges[('section',parts[1])]
            # Validate readback against the document's line endings.
            value = value.replace('\r\n', '\n').replace('\r', '\n').replace('\n', nl)
            replacement = value.rstrip('\r\n') + nl
        elif root=='objects' and len(parts)>1 and parts[1] in self.objects:
            name=parts[1]; start,end=self.ranges[('object',name)]
            obj=values.put(copy.deepcopy(self.objects[name]),parts[2:],value)
            if self.formats[name]=='json': replacement=values.dumps(obj)+nl
            elif len(parts)>2: replacement=yaml.update(self.source[start:end],parts[2:],value)
            else: replacement=yaml.render(obj,newline=nl)
        else: raise ValueError('unsupported or missing writable path: '+path)
        candidate=self.source[:start]+replacement+self.source[end:]
        check=Namespace(candidate,self.filename)
        if check.get(path)!=value: raise ValueError('edit changed managed structure')
        return candidate

    def list_edit(self,name,action,text,done=False):
        if name not in self.lists: raise ValueError('missing list: '+name)
        if '\n' in text or '\r' in text or not text.strip() or '\0' in text: raise ValueError('list text must be one nonempty line')
        if action=='add':
            start,end=self.ranges[('list',name)]
            nl='\r\n' if '\r\n' in self.source else '\r' if '\r' in self.source else '\n'
            replacement=('' if not end or self.source[:end].endswith(('\n','\r')) else nl)+'- ['+('x' if done else ' ')+'] '+text+nl
            return self.source[:end]+replacement+self.source[end:]
        matches=[i for i,v in enumerate(self.lists[name]) if v['text']==text]
        if len(matches)!=1: raise ValueError('list item missing or ambiguous')
        index=matches[0]; expected=action=='check'
        if self.lists[name][index]['done']==expected: return self.source
        pos=self.tasks[name][index]
        return self.source[:pos]+('x' if expected else ' ')+self.source[pos+1:]
