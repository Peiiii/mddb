"""Deliberately small YAML mapping subset, with scalar source ranges."""
import re
from . import values
from .markdown import lines

def scalar(raw):
    s=raw.strip()
    if not s: return None
    if s[0] in '[{"': return values.loads(s)
    if s.startswith("'"):
        if len(s)<2 or not s.endswith("'"): raise ValueError('unclosed YAML string')
        return s[1:-1].replace("''", "'")
    if s[0] in '|>&*!' or s.startswith('- '): raise ValueError('unsupported YAML feature')
    if s.lower() in ('null','~'): return None
    if s.lower() in ('true','false'): return s.lower()=='true'
    if re.fullmatch(r'[+-]?\d+',s): return int(s)
    if re.fullmatch(r'[+-]?(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?',s): return values.validate(float(s))
    return s

def comment_start(s):
    quote=None; escaped=False; depth=0
    for i,c in enumerate(s):
        if quote:
            if c==quote and not escaped: quote=None
            escaped=(c=='\\' and not escaped)
        elif c in "\"'": quote=c
        elif c in '[{': depth+=1
        elif c in ']}': depth-=1
        elif c=='#' and depth==0 and (i==0 or s[i-1].isspace()): return i
    return len(s)

def parse(text):
    records=[]; locations={}
    for number,line in enumerate(lines(text),1):
        raw=line.text
        if not raw.strip() or raw.lstrip().startswith('#'): continue
        if '\t' in raw[:len(raw)-len(raw.lstrip())]: raise ValueError(f'YAML line {number}: tabs in indentation')
        m=re.fullmatch(r'( *)([^:#][^:]*):(?:[ \t]+(.*)|\s*)',raw)
        if not m: raise ValueError(f'YAML line {number}: expected mapping')
        indent=len(m[1]); name=m[2].strip(); tail=m[3] or ''
        if name.startswith(('!','&','*','-','?')): raise ValueError(f'YAML line {number}: unsupported key')
        if name.startswith(('"',"'")): name=scalar(name)
        if not isinstance(name,str): raise ValueError('YAML key must be text')
        end=comment_start(tail); body=tail[:end].rstrip()
        offset=line.start+len(raw)-len(tail)
        records.append((indent,name,body,offset,line.end,number))
    def block(index,indent,prefix):
        result={}
        while index<len(records):
            level,name,body,offset,line_end,number=records[index]
            if level<indent: break
            if level!=indent: raise ValueError(f'YAML line {number}: invalid indentation')
            if name in result: raise ValueError(f'YAML line {number}: duplicate key {name}')
            path=prefix+(name,); locations[path]=(offset,offset+len(body),indent,line_end)
            index+=1
            if index<len(records) and records[index][0]>indent:
                if body: raise ValueError(f'YAML line {number}: cannot indent below scalar')
                result[name],index=block(index,records[index][0],path)
            else: result[name]=scalar(body) if body else {}
        return result,index
    if records and records[0][0]!=0: raise ValueError('YAML root must start at column 1')
    result,index=block(0,0,())
    if index!=len(records): raise ValueError('invalid YAML indentation')
    return result, locations

def render(value,indent=0,newline='\n'):
    if not isinstance(value,dict): raise ValueError('YAML root must be a mapping')
    result=[]
    for k,v in value.items():
        key=values.dumps(k) if re.search(r'[:#\s]',k) else k
        if isinstance(v,dict) and v:
            result.append(' '*indent+key+':'+newline+render(v,indent+2,newline))
        else: result.append(' '*indent+key+': '+values.dumps(v)+newline)
    return ''.join(result)

def update(text, parts, value):
    data,loc=parse(text)
    if tuple(parts) in loc and not isinstance(values.get(data,parts),dict) and not isinstance(value,dict):
        start,end,_,_=loc[tuple(parts)]
        return text[:start]+values.dumps(value)+text[end:]
    # Find the deepest existing map, preserving all unrelated key lines.
    prefix=[]; node=data
    for part in parts[:-1]:
        if not isinstance(node,dict): raise ValueError('cannot descend into scalar')
        if part not in node: break
        node=node[part]; prefix.append(part)
    values.put(data,parts,value)
    if prefix and isinstance(node,dict):
        start,_,indent,line_end=loc[tuple(prefix)]
        candidates=[v[3] for k,v in loc.items() if k[:len(prefix)]==tuple(prefix)]
        end=max(candidates)
        nl='\r\n' if '\r\n' in text else '\r' if '\r' in text else '\n'
        return text[:line_end]+render(values.get(data,prefix),indent+2,nl)+text[end:]
    nl='\r\n' if '\r\n' in text else '\r' if '\r' in text else '\n'
    if parts[0] not in parse(text)[0]:
        addition={}; values.put(addition,parts,value)
        return text+('' if not text or text.endswith(('\r','\n')) else nl)+render(addition,0,nl)
    return render(data,0,nl)
