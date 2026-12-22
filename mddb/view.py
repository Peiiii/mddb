from html.parser import HTMLParser
from pathlib import Path
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from socketserver import TCPServer
from .namespace import Namespace
from .storage import Snapshot

class Placeholder(HTMLParser):
    def __init__(self,text):
        super().__init__(convert_charrefs=False)
        self.text=text; self.offsets=[0]; self.matches=[]; self.open=None
        for line in text.splitlines(True): self.offsets.append(self.offsets[-1]+len(line))
        self.feed(text)
        if self.open is not None or len(self.matches)!=1: raise ValueError('template requires exactly one closed mddb-data script')
    def position(self):
        row,col=self.getpos(); return self.offsets[row-1]+col
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if attrs.get('id')=='mddb-data':
            if tag!='script' or attrs.get('type')!='application/json': raise ValueError('mddb-data must be an application/json script')
            self.open=self.position()+len(self.get_starttag_text())
    def handle_startendtag(self,tag,attrs):
        if dict(attrs).get('id')=='mddb-data': raise ValueError('mddb-data cannot be self-closing')
    def handle_endtag(self,tag):
        if tag=='script' and self.open is not None:
            self.matches.append((self.open,self.position())); self.open=None

def render(template,data):
    start,end=Placeholder(template).matches[0]
    encoded=json.dumps(data,ensure_ascii=False,allow_nan=False)
    for c in '<>&\u2028\u2029': encoded=encoded.replace(c,'\\u%04x'%ord(c))
    return template[:start]+encoded+template[end:]

def payload(source, projection=None):
    snap = Snapshot.read(source)
    data = Namespace(snap.text, snap.path.name).dump()
    return projection.apply(data) if projection else data

def export(source,template,output,*,projection=None):
    source=Path(source); template=Path(template); output=Path(output)
    for original in [source, template, *(projection.inputs if projection else ())]:
        if output.resolve()==original.resolve() or output.exists() and output.samefile(original): raise ValueError('output must differ from source and template')
    result=render(template.read_bytes().decode('utf-8'),payload(source, projection))
    output.write_bytes(result.encode('utf-8'))

class PreviewHandler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send(self,status,data,kind='application/json'):
        body=(json.dumps(data,ensure_ascii=False,allow_nan=False) if kind=='application/json' else data).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type',kind+'; charset=utf-8'); self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path=='/':
            try: self.send(200,self.server.template.read_bytes().decode('utf-8'),'text/html')
            except (OSError,UnicodeError) as error: self.send(500,{'error':str(error)})
        elif self.path=='/api/data':
            try:
                self.send(200,payload(self.server.source, self.server.projection))
            except (OSError,ValueError) as error: self.send(422,{'error':str(error)})
        else: self.send(404,{'error':'not found'})
    def do_POST(self): self.send(405,{'error':'read-only preview'})
    do_PUT=do_DELETE=do_PATCH=do_POST

class LocalHTTPServer(ThreadingHTTPServer):
    def server_bind(self):
        # HTTPServer normally calls getfqdn() here. A local document service
        # must start without depending on the host's reverse-DNS resolver.
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]

def server(source,template,host='127.0.0.1',port=8765,handler=PreviewHandler,*,projection=None):
    if projection:
        Placeholder(Path(template).read_text(encoding="utf-8"))
        payload(Path(source), projection)
    result=LocalHTTPServer((host,port),handler); result.source=Path(source).resolve(); result.template=Path(template).resolve()
    result.projection = projection
    return result

def run(http):
    print('http://%s:%s'%http.server_address,flush=True)
    try: http.serve_forever()
    except KeyboardInterrupt: pass
    finally: http.server_close()
