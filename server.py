#!/usr/bin/env python3
import json, os
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from engine import solve, InputError
from presets import presets
ROOT=Path(__file__).parent/'public'
class Handler(BaseHTTPRequestHandler):
 def send(self,status,data,kind='application/json'):
  payload=(json.dumps(data,allow_nan=False).encode() if kind=='application/json' else data)
  self.send_response(status); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(payload)))
  self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(payload)
 def do_GET(self):
  path=self.path.split('?')[0]
  if path=='/api/presets': return self.send(200,presets())
  if path=='/api/health': return self.send(200,{'project':'fieldplan','status':'ok'})
  files={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8')}
  if path not in files: return self.send(404,{'error':'Not found'})
  file,kind=files[path]; self.send(200,(ROOT/file).read_bytes(),kind)
 def do_POST(self):
  if self.path!='/api/solve': return self.send(404,{'error':'Not found'})
  try:
   length=int(self.headers.get('Content-Length','0'))
   if not 0<length<=100000: return self.send(413,{'error':'Input must be 1 to 100000 bytes'})
   raw=json.loads(self.rfile.read(length),parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Non-finite number')))
   self.send(200,solve(raw))
  except (InputError,ValueError,UnicodeDecodeError) as e: self.send(400,{'error':str(e)})
 def log_message(self,*args): pass
if __name__=='__main__':
 port=int(os.environ.get('PORT','4417'))
 print(f'FieldPlan http://127.0.0.1:{port}',flush=True)
 ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
