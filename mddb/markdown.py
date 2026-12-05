"""Physical-line scanning, pipe tables and lossless cell representation."""
from dataclasses import dataclass
import math
import re
import shlex
import unicodedata
from .storage import Edit

KINDS = {'int':'INTEGER', 'integer':'INTEGER', 'real':'REAL', 'float':'REAL',
         'text':'TEXT', 'bool':'BOOLEAN', 'boolean':'BOOLEAN'}

def key(s):
    return s.translate(str.maketrans('ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'))

@dataclass
class Line:
    text: str
    start: int
    end: int
    newline: str

def lines(text):
    result = []
    pos = 0
    for raw in text.splitlines(True):
        match = re.search(r'(\r\n|\r|\n)$', raw)
        nl = match.group() if match else ''
        result.append(Line(raw[:-len(nl)] if nl else raw, pos, pos+len(raw), nl))
        pos += len(raw)
    return result

def visible(text):
    rows = lines(text)
    active = [False]*len(rows)
    fence = None
    comment = False
    for i, row in enumerate(rows):
        s = row.text.lstrip('\ufeff') if i == 0 else row.text
        if fence:
            if re.fullmatch(r' {0,3}'+re.escape(fence[0])+r'{'+str(fence[1])+r',}\s*',s):
                fence = None
            continue
        if comment:
            if '-->' in s:
                comment = False
            continue
        if s.startswith(('    ','\t')):
            continue
        f = re.match(r' {0,3}(`{3,}|~{3,})',s)
        if f:
            fence = (f[1][0],len(f[1]))
            continue
        if '<!--' in s:
            if not re.fullmatch(r' {0,3}<!--\s*/?mddb:[^\r\n]*-->\s*',s):
                comment = '-->' not in s[s.index('<!--')+4:]
                continue
        active[i] = True
    return rows, active

def attributes(text, allowed):
    result = {}
    for token in shlex.split(text):
        if '=' not in token:
            raise ValueError('anchor requires key=value')
        k,v = token.split('=',1)
        if k not in allowed or k in result:
            raise ValueError('unknown or duplicate anchor field: '+k)
        result[k]=v
    if not result.get('name') or '.' in result['name']:
        raise ValueError('anchor requires a name without dots')
    return result

def split(row):
    text = row.strip()
    cells, buf, escaped = [], '', False
    for c in text:
        if c == '|' and not escaped:
            cells.append(buf.strip()); buf=''
        else:
            buf += c
        if c == '\\':
            escaped = not escaped
        else:
            escaped = False
    cells.append(buf.strip())
    if text.startswith('|'): cells.pop(0)
    if text.endswith('|') and not escaped: cells.pop()
    return cells

def decode(s):
    out=''; i=0
    while i<len(s):
        if s[i]=='\\' and i+1<len(s):
            special=next((v for v in ('<br>','&#32;','&#9;','\\','|') if s.startswith(v,i+1)),None)
            if special:
                out+=special; i+=len(special)+1; continue
        special=next((v for v in ('<br>','&#32;','&#9;') if s.startswith(v,i)),None)
        if special:
            out += {'<br>':'\n','&#32;':' ','&#9;':'\t'}[special]; i+=len(special)
        else:
            out+=s[i]; i+=1
    return out

def encode(value):
    if value is None: return ''
    if isinstance(value, bytes) or isinstance(value,float) and not math.isfinite(value):
        raise ValueError('BLOB and non-finite values cannot be persisted')
    s = ('true' if value else 'false') if type(value) is bool else str(value)
    if '\0' in s: raise ValueError('NUL cannot be persisted')
    s = s.replace('\\','\\\\').replace('|','\\|')
    for literal in ('<br>','&#32;','&#9;'): s=s.replace(literal,'\\'+literal)
    s=s.replace('\r\n','\n').replace('\r','\n').replace('\n','<br>')
    s=re.sub(r'^[ \t]+|[ \t]+$',lambda m: ''.join('&#32;' if c==' ' else '&#9;' for c in m[0]),s)
    return s

def integer(s):
    return bool(re.fullmatch(r'[+-]?\d+',s)) and -(2**63)<=int(s)<2**63

def real(s):
    return bool(re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?',s)) and math.isfinite(float(s)) and (not re.fullmatch(r'[+-]?\d+',s) or integer(s))

def infer(samples):
    xs=[v for v in samples if v is not None]
    if not xs: return 'TEXT'
    if all(integer(v) for v in xs): return 'INTEGER'
    if all(real(v) for v in xs): return 'REAL'
    if all(v.lower() in ('true','false') for v in xs): return 'BOOLEAN'
    return 'TEXT'

def convert(value,kind):
    if value is None: return None
    s=str(value)
    if kind=='TEXT': return s
    if kind=='INTEGER' and integer(s): return int(s)
    if kind=='REAL' and real(s): return float(s)
    if kind=='BOOLEAN' and s.lower() in ('true','false','0','1'): return s.lower() in ('true','1')
    raise ValueError('invalid '+kind+' value: '+s)

@dataclass
class Column:
    name: str
    kind: str
    alignment: str = ''
    explicit: bool = False

@dataclass
class Table:
    name: str
    source: str
    columns: list
    rows: list
    pk: str
    start: int
    end: int
    indent: str
    newline: str
    terminated: bool

    def render(self, names, rows):
        cols={key(c.name):c for c in self.columns}
        encoded=[]
        for row in rows:
            result=[]
            for name,value in zip(names,row):
                col=cols.get(key(name))
                if col and value is not None and col.kind=='BOOLEAN':
                    value=convert(str(value),col.kind)
                if col and col.explicit and value is not None:
                    value=convert('true' if value is True else 'false' if value is False else str(value),col.kind)
                result.append(encode(value))
            encoded.append(result)
        def width(s):
            return sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in s)
        widths=[max(3,width(n),*(width(r[i]) for r in encoded)) for i,n in enumerate(names)]
        def line(row):
            return self.indent+'| '+' | '.join(v+' '*(w-width(v)) for v,w in zip(row,widths))+' |'
        sep=[]
        for n,w in zip(names,widths):
            a=cols[key(n)].alignment if key(n) in cols else ''
            sep.append((':' if 'left' in a else '-')+'-'*(w-2)+(':' if 'right' in a else '-'))
        result=self.newline.join([line(names),line(sep)]+[line(r) for r in encoded])
        return result+(self.newline if self.terminated else '')

def parse(text):
    ls,active=visible(text)
    tables=[]; heading=None; i=0
    while i<len(ls):
        s=ls[i].text.lstrip('\ufeff') if i==0 else ls[i].text
        if not active[i]: i+=1; continue
        h=re.match(r' {0,3}#{1,6}[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$',s)
        if h: heading=h[1]
        if i+1<len(ls) and active[i+1] and re.fullmatch(r' {0,3}(?:=+|-+)\s*',ls[i+1].text) and s.strip() and '|' not in s:
            heading=s.strip()
        if i+1>=len(ls) or not active[i+1] or '|' not in s:
            i+=1; continue
        names=split(s); sep=split(ls[i+1].text)
        if len(names)!=len(sep) or not sep or not all(re.fullmatch(r':?-+:?',v) for v in sep):
            i+=1; continue
        if any(not n for n in names) or len({key(n) for n in names})!=len(names): raise ValueError('empty or duplicate table header')
        attrs={}; source='heading' if heading else 'default'
        if i and active[i-1]:
            a=re.fullmatch(r' {0,3}<!--\s*mddb:table\s+(.+?)\s*-->\s*',ls[i-1].text)
            if a: attrs=attributes(a[1],{'name','pk','schema'}); source='anchor'
        schema={}
        for declaration in attrs.get('schema','').split(','):
            if declaration:
                n,k=declaration.split(':',1); n=key(n.strip()); k=k.strip().lower()
                if n not in {key(v) for v in names} or n in schema or k not in KINDS: raise ValueError('invalid schema: '+declaration)
                schema[n]=KINDS[k]
        pk=attrs.get('pk')
        if pk:
            matches=[n for n in names if key(n)==key(pk)]
            if not matches: raise ValueError('primary key not in headers')
            pk=matches[0]
        data=[]; j=i+2
        while j<len(ls) and active[j] and '|' in ls[j].text and not re.match(r' {0,3}(?:#|<!--|[-*+]\s)',ls[j].text):
            row=split(ls[j].text)
            if len(row)>len(names): break
            row += ['']*(len(names)-len(row))
            data.append([decode(v) if v else None for v in row]); j+=1
        columns=[]
        for ci,n in enumerate(names):
            kind=schema.get(key(n)) or infer([r[ci] for r in data])
            alignment=('left' if sep[ci].startswith(':') else '')+('right' if sep[ci].endswith(':') else '')
            columns.append(Column(n,kind,alignment,key(n) in schema))
            for row in data: row[ci]=convert(row[ci],kind)
        if pk:
            ids=[r[names.index(pk)] for r in data]
            if any(v is None for v in ids) or len(set(ids))!=len(ids): raise ValueError('primary key must be non-null and unique')
        tables.append(Table(attrs.get('name',heading),source,columns,data,pk,ls[i].start+(1 if i==0 and text.startswith('\ufeff') else 0),ls[j-1].end,
                            re.match(r' *',s)[0],ls[i].newline or '\n',bool(ls[j-1].newline)))
        i=j
    explicit={key(t.name) for t in tables if t.source=='anchor'}
    if len(explicit)!=sum(t.source=='anchor' for t in tables): raise ValueError('duplicate explicit table name')
    reserved=explicit|{key(t.name) for t in tables if t.name}
    natural_counts={}
    for t in tables:
        if t.name: natural_counts[key(t.name)]=natural_counts.get(key(t.name),0)+1
    counts={}; used=set(explicit)
    for i,t in enumerate(tables):
        if t.source!='anchor':
            natural=t.name or ('t' if len(tables)==1 else 'table_'+str(i+1))
            repeated=natural_counts.get(key(natural),0)>1
            if key(natural) in used or repeated:
                count=counts.get(key(natural),0)+1
                while key(natural+'_'+str(count)) in reserved|used: count+=1
                counts[key(natural)]=count; t.name=natural+'_'+str(count)
            else: t.name=natural
            used.add(key(t.name))
        if key(t.name).startswith('sqlite_'): raise ValueError('reserved sqlite_ name')
    return tables
