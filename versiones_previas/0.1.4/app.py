"""Servidor local de demostración. Iniciar: python app.py"""
import json,csv,io,sys,logging
from pathlib import Path
from urllib.parse import urlparse
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from core import Store
ROOT=Path(__file__).resolve().parent

def make_handler(store):
 class Handler(BaseHTTPRequestHandler):
    def send(self,status,body,kind='application/json; charset=utf-8'):
        data=json.dumps(body,ensure_ascii=False,allow_nan=False).encode() if kind.startswith('application/json') else body.encode()
        self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)))
        self.send_header('X-Content-Type-Options','nosniff');self.send_header('Cache-Control','no-store');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
        self.end_headers();self.wfile.write(data)
    def host_ok(self):
        # Defensa contra DNS rebinding: solo se atienden peticiones dirigidas al equipo local.
        port=self.server.server_port
        return self.headers.get('Host') in [f'127.0.0.1:{port}',f'localhost:{port}']
    def do_GET(self):
        if not self.host_ok():return self.send(403,{'error':'Host no permitido'})
        route=urlparse(self.path).path
        if route=='/':return self.send(200,(ROOT/'static/index.html').read_text(encoding='utf-8'),'text/html; charset=utf-8')
        if route=='/favicon.ico':self.send_response(204);self.end_headers();return
        if route=='/api/products':return self.send(200,store.products())
        if route=='/api/history':return self.send(200,store.history())
        if route=='/api/tracking':return self.send(200,store.tracking())
        if route=='/api/metrics':return self.send(200,json.loads((ROOT/'data/metrics.json').read_text(encoding='utf-8')))
        if route=='/api/export':
            out=io.StringIO();w=csv.writer(out);w.writerow(['ejecucion','fecha','sku','modelo','origen','stock','consumo_plazo','pedido_sugerido'])
            for r in store.history():w.writerow([r['id'],r['created'],r['sku'],r['model'],r['origin'],r['stock'],r['lead_consumption'],r['suggested_order']])
            return self.send(200,out.getvalue(),'text/csv; charset=utf-8')
        self.send(404,{'error':'Ruta no encontrada'})
    def do_POST(self):
        try:
            if not self.host_ok():return self.send(403,{'error':'Host no permitido'})
            origin=self.headers.get('Origin')
            if origin and origin not in [f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}']:return self.send(403,{'error':'Origen no permitido'})
            if not self.headers.get('Content-Type','').startswith('application/json'):return self.send(415,{'error':'Se requiere JSON'})
            length=int(self.headers.get('Content-Length',0))
            if not 0<length<=4_000_000:return self.send(413,{'error':'Tamaño no permitido'})
            data=json.loads(self.rfile.read(length))
            if not isinstance(data,dict):raise ValueError('Se requiere un objeto JSON')
            if self.path=='/api/forecast':return self.send(200,store.forecast(data.get('sku'),data.get('model','mean_28'),data.get('pending_receipts',0)))
            if self.path=='/api/import':return self.send(200,store.import_csv(data['csv']))
            self.send(404,{'error':'Ruta no encontrada'})
        except (ValueError,KeyError,TypeError,OverflowError) as e:self.send(400,{'error':str(e)})
        except Exception:
            logging.exception('Error al procesar la operación local')
            self.send(500,{'error':'No se pudo completar la operación. Revisa el registro local.'})
    def log_message(self,*args):pass
 return Handler

if __name__=='__main__':
    port=int(sys.argv[1]) if len(sys.argv)>1 else 8765
    server=ThreadingHTTPServer(('127.0.0.1',port),make_handler(Store(ROOT)))
    print(f'SmartStock AI: http://127.0.0.1:{port}  (Ctrl+C para detener)',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:server.server_close()
