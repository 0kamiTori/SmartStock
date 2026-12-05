"""Servidor de SmartStock AI.
Local: python app.py  (http://127.0.0.1:8765)
Nube:  Render ejecuta `python app.py` con HOST=0.0.0.0 y PORT; Vercel usa el objeto WSGI `app` de este archivo.
"""
import json,csv,io,os,re,sys,logging,threading
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from core import Store
ROOT=Path(__file__).resolve().parent
CSP="default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'"

def public_hosts():
    """Dominios públicos admitidos (sin puerto): ALLOWED_HOSTS y los que publican Render y Vercel."""
    names=os.environ.get('ALLOWED_HOSTS','').split(',')
    names+=[os.environ.get(k,'') for k in ('RENDER_EXTERNAL_HOSTNAME','VERCEL_URL','VERCEL_BRANCH_URL','VERCEL_PROJECT_PRODUCTION_URL')]
    return {n.strip().lower() for n in names if n.strip()}

def on_vercel():
    # Vercel solo entrega a la función peticiones de dominios asignados al proyecto (incluidos sus alias).
    return os.environ.get('VERCEL')=='1'

def host_ok(host,port):
    # Defensa contra DNS rebinding: equipo local o dominios públicos declarados.
    host=(host or '').lower()
    if on_vercel() and host:return True
    return host in (f'127.0.0.1:{port}',f'localhost:{port}') or host.split(':')[0] in public_hosts()

def origin_ok(origin,host,port):
    # Defensa CSRF: el Origin, si viene, debe ser el mismo sitio.
    if not origin:return True
    if origin in (f'http://127.0.0.1:{port}',f'http://localhost:{port}'):return True
    return ((host or '').lower().split(':')[0] in public_hosts() or on_vercel()) and origin.lower()==f'https://{(host or "").lower()}'

def handle(store,method,path,headers,read_body,port):
    """Atiende una petición y devuelve (estado, tipo, bytes). Común al servidor local y a WSGI."""
    def out(status,body,kind='application/json; charset=utf-8'):
        data=json.dumps(body,ensure_ascii=False,allow_nan=False).encode() if kind.startswith('application/json') else body.encode()
        return status,kind,data
    host=headers.get('Host')
    try:
        if not host_ok(host,port):return out(403,{'error':'Host no permitido'})
        route=urlparse(path).path
        if method=='GET':
            if route=='/':return out(200,(ROOT/'static/index.html').read_text(encoding='utf-8'),'text/html; charset=utf-8')
            if route=='/favicon.ico':return 204,None,b''
            if route=='/api/products':return out(200,store().products())
            if route=='/api/history':return out(200,store().history())
            if route=='/api/tracking':return out(200,store().tracking())
            if route=='/api/metrics':return out(200,json.loads((ROOT/'data/metrics.json').read_text(encoding='utf-8')))
            if route=='/api/export':
                o=io.StringIO();w=csv.writer(o);w.writerow(['ejecucion','fecha','sku','modelo','origen','stock','consumo_plazo','pedido_sugerido'])
                for r in store().history():w.writerow([r['id'],r['created'],r['sku'],r['model'],r['origin'],r['stock'],r['lead_consumption'],r['suggested_order']])
                return out(200,o.getvalue(),'text/csv; charset=utf-8')
            # 0.2.0: almacenes y auditorías
            if route=='/api/warehouses':return out(200,store().wh.overview())
            if route=='/api/reconciliation':return out(200,store().wh.reconciliation())
            if route=='/api/audits':return out(200,store().wh.list())
            if route=='/api/audits/verify':return out(200,store().wh.verify())
            if route=='/api/movements':
                w=(parse_qs(urlparse(path).query).get('warehouse') or [None])[0]
                return out(200,store().wh.movements(w))
            m=re.fullmatch(r'/api/warehouses/([A-Z0-9-]{1,20})',route)
            if m:return out(200,store().wh.detail(m[1]))
            m=re.fullmatch(r'/api/audits/(\d{1,9})(/export)?',route)
            if m:return out(200,store().wh.export(int(m[1])),'text/csv; charset=utf-8') if m[2] else out(200,store().wh.get(int(m[1])))
            return out(404,{'error':'Ruta no encontrada'})
        if method!='POST':return out(405,{'error':'Método no permitido'})
        if not origin_ok(headers.get('Origin'),host,port):return out(403,{'error':'Origen no permitido'})
        if not headers.get('Content-Type','').startswith('application/json'):return out(415,{'error':'Se requiere JSON'})
        length=int(headers.get('Content-Length') or 0)
        if not 0<length<=4_000_000:return out(413,{'error':'Tamaño no permitido'})
        data=json.loads(read_body(length))
        if not isinstance(data,dict):raise ValueError('Se requiere un objeto JSON')
        if route=='/api/forecast':return out(200,store().forecast(data.get('sku'),data.get('model','mean_28'),data.get('pending_receipts',0)))
        if route=='/api/import':
            if os.environ.get('SMARTSTOCK_ALLOW_IMPORT','1')=='0':return out(403,{'error':'La importación está desactivada en esta instalación pública.'})
            return out(200,store().import_csv(data['csv']))
        if route=='/api/audits':return out(200,store().wh.create(data))
        m=re.fullmatch(r'/api/audits/(\d{1,9})/(counts|simulate|close|void)',route)
        if m:
            aid,action=int(m[1]),m[2];wh=store().wh
            if action=='counts':return out(200,wh.save_counts(aid,data.get('lines')))
            if action=='simulate':return out(200,wh.simulate(aid))
            if action=='close':return out(200,wh.close(aid,data.get('apply_adjustments',False),data.get('approved_by')))
            return out(200,wh.void(aid,data.get('reason')))
        return out(404,{'error':'Ruta no encontrada'})
    except KeyError as e:
        msg=e.args[0] if e.args and isinstance(e.args[0],str) and ' ' in e.args[0] else f'Falta el campo {e}'
        return out(404 if 'no encontrad' in msg else 400,{'error':msg})
    except (ValueError,TypeError,OverflowError) as e:return out(400,{'error':str(e)})
    except Exception:
        logging.exception('Error al procesar la operación')
        return out(500,{'error':'No se pudo completar la operación. Revisa el registro del servidor.'})

def make_handler(store):
 class Handler(BaseHTTPRequestHandler):
    def respond(self,method):
        status,kind,data=handle(lambda:store,method,self.path,self.headers,self.rfile.read,self.server.server_port)
        self.send_response(status)
        if kind:
            self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)))
            self.send_header('X-Content-Type-Options','nosniff');self.send_header('Cache-Control','no-store');self.send_header('Content-Security-Policy',CSP)
        self.end_headers()
        if data:self.wfile.write(data)
    def do_GET(self):self.respond('GET')
    def do_POST(self):self.respond('POST')
    def log_message(self,*args):pass
 return Handler

# --- WSGI (Vercel). El almacén se crea en la primera petición, no al importar. ---
_store=None;_lock=threading.Lock()
def _get_store():
    global _store
    with _lock:
        if _store is None:
            if not os.environ.get('DATABASE_URL') and os.environ.get('VERCEL'):
                os.environ.setdefault('SMARTSTOCK_RUNTIME','/tmp/smartstock')  # único directorio escribible en Vercel
            _store=Store(ROOT)
        return _store

def app(environ,start_response):
    headers={'Host':environ.get('HTTP_HOST',''),'Origin':environ.get('HTTP_ORIGIN'),
             'Content-Type':environ.get('CONTENT_TYPE',''),'Content-Length':environ.get('CONTENT_LENGTH','')}
    path=environ.get('PATH_INFO','/')+('?'+environ['QUERY_STRING'] if environ.get('QUERY_STRING') else '')
    status,kind,data=handle(_get_store,environ.get('REQUEST_METHOD','GET'),path,headers,environ['wsgi.input'].read,None)
    reason={200:'OK',204:'No Content',400:'Bad Request',403:'Forbidden',404:'Not Found',405:'Method Not Allowed',413:'Payload Too Large',415:'Unsupported Media Type',500:'Internal Server Error'}[status]
    h=[('Content-Type',kind),('Content-Length',str(len(data))),('X-Content-Type-Options','nosniff'),('Cache-Control','no-store'),('Content-Security-Policy',CSP)] if kind else []
    start_response(f'{status} {reason}',h)
    return [data]

if __name__=='__main__':
    port=int(sys.argv[1]) if len(sys.argv)>1 else int(os.environ.get('PORT',8765))
    bind=os.environ.get('HOST','127.0.0.1')
    server=ThreadingHTTPServer((bind,port),make_handler(Store(ROOT)))
    print(f'SmartStock AI: http://{"127.0.0.1" if bind=="127.0.0.1" else bind}:{port}  (Ctrl+C para detener)',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:server.server_close()
