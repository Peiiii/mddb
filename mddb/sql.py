"""SQLite projection with a per-statement authorizer and one physical write target."""
import re
import sqlite3
from pathlib import Path
from . import markdown

def quote(s): return '"'+s.replace('"','""')+'"'

TOKEN=re.compile(r'\s+|--[^\r\n]*|/\*.*?\*/|\'(?:\'\'|[^\'])*\'|"(?:""|[^"])*"|`(?:``|[^`])*`|\[[^\]]*\]|[A-Za-z_\u0080-\uffff][\w\u0080-\uffff]*|.',re.S)

def tokens(sql):
    return [t for t in TOKEN.findall(sql) if not t.isspace() and not t.startswith(('--','/*'))]

def unquote(s):
    if s.startswith('['): return s[1:-1]
    if s[:1] in ('"','`'): return s[1:-1].replace(s[0]*2,s[0])
    return s

def target(sql):
    ts=tokens(sql); depth=0; at=None
    for i,t in enumerate(ts):
        if t=='(': depth+=1
        elif t==')': depth-=1
        elif depth==0 and t.upper() in ('INSERT','UPDATE','DELETE','ALTER'):
            at=i; break
    if at is None: raise ValueError('only INSERT, UPDATE, DELETE or ALTER TABLE ADD is writable')
    action=ts[at].upper(); i=at+1
    if action in ('INSERT','UPDATE') and i<len(ts) and ts[i].upper()=='OR': i+=2
    if action=='INSERT':
        if i>=len(ts) or ts[i].upper()!='INTO': raise ValueError('expected INSERT INTO')
        i+=1
    elif action=='DELETE':
        if i>=len(ts) or ts[i].upper()!='FROM': raise ValueError('expected DELETE FROM')
        i+=1
    elif action=='ALTER':
        if i>=len(ts) or ts[i].upper()!='TABLE': raise ValueError('expected ALTER TABLE')
        i+=1
    if i>=len(ts): raise ValueError('missing write target')
    name=unquote(ts[i]); i+=1
    if i<len(ts) and ts[i]=='.':
        if markdown.key(name)!='main' or i+1>=len(ts): raise ValueError('only main database is writable')
        name=unquote(ts[i+1]); i+=2
    if action=='ALTER' and (i>=len(ts) or ts[i].upper()!='ADD'): raise ValueError('only ADD COLUMN is supported')
    return name,action

def project(tables,filename,write_name=None):
    connection=sqlite3.connect(':memory:')
    connection.execute('PRAGMA temp_store=MEMORY')
    aliases={markdown.key(t.name):t for t in tables}
    if len(tables)==1:
        for a in ('t',Path(filename).stem):
            if not markdown.key(a).startswith('sqlite_'): aliases[markdown.key(a)]=tables[0]
    selected=aliases.get(markdown.key(write_name)) if write_name else None
    if write_name and selected is None: raise ValueError('unknown table: '+write_name)
    physical={}
    for t in tables:
        n=write_name if t is selected else t.name; physical[id(t)]=n
        definitions=[quote(c.name)+' '+('INTEGER' if c.kind=='BOOLEAN' else c.kind)+(' NOT NULL UNIQUE' if c.name==t.pk else '') for c in t.columns]
        connection.execute('CREATE TABLE '+quote(n)+' ('+', '.join(definitions)+')')
        connection.executemany('INSERT INTO '+quote(n)+' VALUES ('+','.join('?' for _ in t.columns)+')',t.rows)
    for alias,t in aliases.items():
        if markdown.key(physical[id(t)])!=alias:
            connection.execute('CREATE VIEW '+quote(alias)+' AS SELECT * FROM '+quote(physical[id(t)]))
    connection.commit()
    return connection,selected

def authorize(write_name=None,alter=False):
    readable={sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ,sqlite3.SQLITE_RECURSIVE}
    def check(action,a,b,db,source):
        if action in readable: return sqlite3.SQLITE_OK
        if action==sqlite3.SQLITE_FUNCTION:
            return sqlite3.SQLITE_DENY if (b or a or '').lower() in ('load_extension','writefile','readfile') else sqlite3.SQLITE_OK
        if action==sqlite3.SQLITE_TRANSACTION: return sqlite3.SQLITE_OK
        if alter and action==sqlite3.SQLITE_ALTER_TABLE and a=='main' and markdown.key(b or '')==markdown.key(write_name or ''): return sqlite3.SQLITE_OK
        if write_name and db=='main':
            if action in (sqlite3.SQLITE_INSERT,sqlite3.SQLITE_UPDATE,sqlite3.SQLITE_DELETE) and markdown.key(a or '')==markdown.key(write_name): return sqlite3.SQLITE_OK
            if alter and action==sqlite3.SQLITE_ALTER_TABLE and markdown.key(b or '')==markdown.key(write_name): return sqlite3.SQLITE_OK
            if alter and action==sqlite3.SQLITE_UPDATE and a=='sqlite_master': return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY
    return check

def query(text,filename,sql):
    connection,_=project(markdown.parse(text),filename)
    try:
        connection.execute('PRAGMA query_only=ON'); connection.set_authorizer(authorize())
        cursor=connection.execute(sql)
        if not cursor.description: raise ValueError('query must return columns')
        names=[c[0] for c in cursor.description]; reserved=set(names); used=set(); unique=[]
        for n in names:
            candidate=n; suffix=1
            if candidate in used:
                while True:
                    candidate=n+'_'+str(suffix); suffix+=1
                    if candidate not in used|reserved: break
            unique.append(candidate); used.add(candidate)
        return unique,cursor.fetchall()
    finally: connection.close()

def execute(text,filename,sql):
    name,action=target(sql); tables=markdown.parse(text)
    connection,t=project(tables,filename,name)
    try:
        connection.set_authorizer(authorize(name,action=='ALTER'))
        connection.execute(sql)
        # None disables authorizers only on Python 3.11+. The remaining
        # operation is a read-back, so install the read-only policy on all versions.
        connection.set_authorizer(authorize())
        cursor=connection.execute('SELECT * FROM '+quote(name))
        names=[c[0] for c in cursor.description]; rows=cursor.fetchall()
        if names==[c.name for c in t.columns] and rows==[tuple(r) for r in t.rows]: return text
        replacement=t.render(names,rows)
        candidate=text[:t.start]+replacement+text[t.end:]
        markdown.parse(candidate)
        return candidate
    finally: connection.close()
