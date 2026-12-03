"""Local browser preview; real Python solver, not a mocked result."""
import json, sys
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from solver import parser, optimize
ROOT=Path(__file__).resolve().parent
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT/'ui'),**kw)
    def do_POST(self):
        if self.path!='/api/solve': self.send_error(404); return
        try:
            if int(self.headers.get('Content-Length','0'))>100000: raise ValueError('Request too large')
            r=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            a=parser().parse_args([])
            for k in ['level','slots','carry','tank','default_stars','min_tanks','min_traits','top','seconds','require_core_traits']: setattr(a,k,r[k])
            a.jazz_mode=r.get('jazz_mode','prefer')
            if a.jazz_mode not in ('off','prefer','require'): raise ValueError('Invalid Jazz mode')
            for k in ['emblems','unlocked','ban','require','items','stars']: setattr(a,k,','.join(r[k]))
            body=optimize(a); code=200
        except Exception as e: body={'error':str(e)}; code=400
        data=json.dumps(body,ensure_ascii=False).encode('utf-8');self.send_response(code);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
if __name__=='__main__':
    port=int(sys.argv[1]) if len(sys.argv)>1 else 8765
    print(f'Open http://127.0.0.1:{port}',flush=True);ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
