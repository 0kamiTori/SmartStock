"""Inferencia y escenarios de inventario. No ajusta modelos sobre el test."""
import json, math, hashlib, sqlite3, csv, io, os
from pathlib import Path
from datetime import date, timedelta, datetime, timezone
from contextlib import contextmanager
import numpy as np

MODELS={'mean_28':'Promedio de 28 días','ridge':'Ridge','decision_tree':'Árbol de regresión','random_forest':'Bosque aleatorio'}
# Multiplicador del stock de seguridad del catálogo (0.1.2). Elegido en training/fase_09 para 90 % de
# servicio en cada SKU con pedidos cada 3-5 días y llegada en el día del plazo. Antes (0.1.1): 1.0.
SAFETY_MULTIPLIER=1.25
# Seguimiento (0.1.3): solo se mide con días posteriores al fin de los datos entregados, que ya se usaron
# para entrenar, validar y probar. Fechas de corte cada TRACKING_STEP días desde TRACKING_FROM.
TRACKING_FROM=date(2026,10,9);TRACKING_STEP=7
def now():return datetime.now(timezone.utc).isoformat()
def finite(v):
    if isinstance(v,bool):raise ValueError('La cantidad debe ser numérica, no verdadero/falso')
    v=float(v)
    if not math.isfinite(v) or v<0:raise ValueError('Cantidad negativa o no finita')
    return v
def features(sku,history,day):
    tail=np.array([history[day-timedelta(days=i)] for i in range(28,0,-1)])
    positive=[d for d,v in history.items() if d<day and v>0]
    if not positive:raise ValueError('No hay venta positiva anterior')
    row={'sku':sku,'target_day_of_week':day.weekday(),'target_month':day.month,'target_is_weekend':int(day.weekday()>=5),
         'sales_mean_7':tail[-7:].mean(),'sales_mean_28':tail.mean(),'sales_std_14':tail[-14:].std(),
         'sales_nonzero_rate_28':(tail>0).mean(),'days_since_last_sale':(day-max(positive)).days}
    row.update({f'sales_lag_{i}':history[day-timedelta(days=i)] for i in [1,7,14,28]})
    return row
def tree_predict(node,x):
    while 'feature' in node:node=node['left'] if x[node['feature']]<=node['threshold'] else node['right']
    return node['value']
def predict(model,row):
    skus=model.get('skus',model.get('sku_levels')); fields=model.get('features',model.get('numeric_features'))
    if row['sku'] not in skus:raise ValueError('SKU no aprendido por el modelo')
    x=np.array([row[k] for k in fields],float)
    cat=np.array([float(row['sku']==s) for s in skus])
    if 'coef' in model:
        x=np.r_[(x-np.array(model['numeric_mean']))/np.array(model['numeric_scale']),cat]
        y=model['intercept']+x@np.array(model['coef'])
    else:
        x=np.r_[x,cat];y=np.mean([tree_predict(t,x) for t in model['trees']])
    if not np.isfinite(y):raise ValueError('Salida no finita')
    return float(max(0,y))

class _PgConn:
    """Adaptador mínimo para PostgreSQL (Neon): traduce el SQL de SQLite usado en esta clase."""
    def __init__(self,conn):self.conn=conn
    @staticmethod
    def sql(q):
        q=q.replace('?','%s').replace(' REAL',' DOUBLE PRECISION').replace('id INTEGER PRIMARY KEY','id SERIAL PRIMARY KEY')
        return 'SELECT pg_advisory_xact_lock(1)' if q.strip()=='BEGIN IMMEDIATE' else q  # escritura exclusiva, como BEGIN IMMEDIATE en SQLite
    def execute(self,q,params=()):
        cur=self.conn.cursor()
        if q.startswith(('INSERT INTO forecasts','INSERT INTO audits','INSERT INTO movements')):
            cur.execute(self.sql(q)+' RETURNING id',params);return type('Inserted',(),{'lastrowid':cur.fetchone()[0]})()
        cur.execute(self.sql(q),params);return cur
    def executemany(self,q,rows):self.conn.cursor().executemany(self.sql(q),rows)
    def executescript(self,script):
        for q in script.split(';'):
            if q.strip():self.execute(q)

class Store:
    def __init__(self,root,database_url=None,seed=True):
        # seed=False: crea las tablas vacías (lo usa la restauración de respaldos).
        self.root=Path(root)
        # Base de datos: PostgreSQL (p. ej. Neon) si hay DATABASE_URL; si no, SQLite local (comportamiento 0.1.4).
        self.database_url=database_url if database_url is not None else os.environ.get('DATABASE_URL','')
        runtime=Path(os.environ.get('SMARTSTOCK_RUNTIME',self.root/'runtime'))
        if not self.database_url:runtime.mkdir(parents=True,exist_ok=True)
        self.db=runtime/'inventario.sqlite3'
        self.models={n:json.loads((self.root/f'models/{n}.json').read_text(encoding='utf-8')) for n in MODELS if n!='mean_28'}
        self.versions={n:hashlib.sha256((self.root/f'models/{n}.json').read_bytes()).hexdigest() for n in self.models}
        self.versions['mean_28']='mean28-fixed-origin-v1'
        seed_demo=False
        with self.connect() as c:
            if self.database_url:c.execute('SELECT pg_advisory_xact_lock(?)',(20261205,))  # evita sembrar dos veces en arranques simultáneos
            c.executescript('CREATE TABLE IF NOT EXISTS daily(sku TEXT,date TEXT,sales REAL,stock REAL,PRIMARY KEY(sku,date)); CREATE TABLE IF NOT EXISTS forecasts(id INTEGER PRIMARY KEY,created TEXT,payload TEXT); CREATE TABLE IF NOT EXISTS imports(id INTEGER PRIMARY KEY,created TEXT,rows INTEGER,sha256 TEXT);')
            if seed and not c.execute('SELECT COUNT(*) FROM daily').fetchone()[0]:
                rows=[]
                with (self.root/'data/serie_diaria_sku.csv').open(encoding='utf-8',newline='') as f:
                    for r in csv.DictReader(f):
                        if r['sales_qty'] and r['ending_stock_balance']:
                            rows.append((r['sku'],r['date'],finite(r['sales_qty']),finite(r['ending_stock_balance'])))
                c.executemany('INSERT INTO daily VALUES(?,?,?,?)',rows)
                seed_demo=os.environ.get('SMARTSTOCK_SEED_DEMO','')=='1'
        with (self.root/'data/catalogo_parametros.csv').open(encoding='utf-8',newline='') as f:
            self.catalog={r['sku']:r for r in csv.DictReader(f)}
        self.leads=json.loads((self.root/'data/lead_times.json').read_text())
        # En la nube: si la base se acaba de crear, se cargan también los 55 días sintéticos de demostración.
        if seed_demo:self.import_csv((self.root/'data/demo/ventas_sinteticas_2026-10-10_a_2026-12-03.csv').read_text(encoding='utf-8'))
        # 0.2.0: almacenes ficticios, inventario por ubicación y auditorías (módulo almacenes.py).
        from almacenes import Warehouses
        self.wh=Warehouses(self,seed=seed)
        # 0.3.0: usuarios, sesiones y roles (auth.py).
        from auth import Auth
        self.auth=Auth(self,seed=seed)
    @contextmanager
    def connect(self):
        if self.database_url:
            import psycopg
            conn=psycopg.connect(self.database_url,connect_timeout=15,prepare_threshold=None)  # compatible con el pooler de Neon
            try:
                yield _PgConn(conn);conn.commit()
            except BaseException:
                conn.rollback();raise
            finally:conn.close()
            return
        conn=sqlite3.connect(self.db,timeout=10)
        try:
            with conn:yield conn
        finally:conn.close()
    def products(self):
        with self.connect() as c:
            return [{**self.catalog[s],'last_date':d,'stock':stock} for s,d,stock in c.execute('SELECT d.sku,d.date,d.stock FROM daily d JOIN (SELECT sku,MAX(date) md FROM daily GROUP BY sku) x ON d.sku=x.sku AND d.date=x.md ORDER BY d.sku')]
    def forecast(self,sku,model='mean_28',pending=0):
        if not isinstance(sku,str) or not isinstance(model,str):raise ValueError('sku y model deben ser texto')
        if sku not in self.catalog or model not in MODELS:raise ValueError('Producto o modelo desconocido')
        pending=finite(pending)
        with self.connect() as c:rows=c.execute('SELECT date,sales,stock FROM daily WHERE sku=? ORDER BY date',(sku,)).fetchall()
        origin=date.fromisoformat(rows[-1][0]);stock=rows[-1][2];history={date.fromisoformat(d):v for d,v,_ in rows}
        if any(origin-timedelta(days=i) not in history for i in range(28)):raise ValueError('Faltan días en las últimas cuatro semanas')
        source_sha=hashlib.sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest()
        days=[{'date':d.isoformat(),'units':q} for d,q in self.predict_path(sku,model,history,origin,30)]
        lead=int(self.leads[sku]);consumption=sum(d['units'] for d in days[:lead]);safety_catalog=finite(self.catalog[sku]['safety_stock']);safety=SAFETY_MULTIPLIER*safety_catalog
        total=0;depletion=origin.isoformat() if stock==0 else None
        for d in days:
            total+=d['units']
            if depletion is None and total>=stock:depletion=d['date']
        result={'sku':sku,'model':model,'model_name':MODELS[model],'model_version':self.versions[model],
          'model_fit_end':'2026-08-10' if model!='mean_28' else None,'origin':origin.isoformat(),'stock':stock,
          'lead_days':lead,'lead_consumption':consumption,'safety_stock':safety,'safety_stock_catalog':safety_catalog,'safety_multiplier':SAFETY_MULTIPLIER,'pending_receipts':pending,
          'suggested_order':max(0,math.ceil(consumption+safety-stock-pending)),
          'conditional_depletion_date':depletion,'horizon_days':30,'source_sha256':source_sha,'days':days,
          'scenario':'Agotamiento sin recepciones, mermas ni transferencias. Reorden descuenta recepciones pendientes declaradas.',
          'status':'experimental; datos iniciales sintéticos; requiere aprobación humana'}
        with self.connect() as c:
            cur=c.execute('INSERT INTO forecasts(created,payload) VALUES(?,?)',(now(),json.dumps(result,ensure_ascii=False)));result['run_id']=cur.lastrowid
        return result
    def predict_path(self,sku,model,history,origin,n):
        """Pronóstico recursivo de origen fijo: los días tras el origen usan predicciones, nunca ventas futuras."""
        h=dict(history);mean=float(np.mean([h[origin-timedelta(days=i)] for i in range(28)]));out=[]
        for i in range(1,n+1):
            day=origin+timedelta(days=i)
            qty=mean if model=='mean_28' else predict(self.models[model],features(sku,h,day))
            h[day]=qty;out.append((day,qty))
        return out
    def tracking(self):
        """Error real del consumo en plazo con los días registrados después de TRACKING_FROM (no guarda nada).
        En cada fecha de corte, cada método pronostica con la historia hasta ese día y se compara con lo vendido
        en los L días siguientes. Las ventanas con algún día sin stock se excluyen del error: ahí la venta
        registrada es menor que la demanda (venta censurada)."""
        with self.connect() as c:rows=c.execute('SELECT sku,date,sales,stock FROM daily ORDER BY sku,date').fetchall()
        data={}
        for sku,d,s,st in rows:data.setdefault(sku,{})[date.fromisoformat(d)]=(s,st)
        windows=[];skus=[]
        for sku in sorted(data):
            sales={d:v[0] for d,v in data[sku].items()};last=max(sales);L=int(self.leads[sku])
            after=[d for d in sales if d>TRACKING_FROM]
            skus.append({'sku':sku,'days':len(after),'stockout_days':sum(data[sku][d][1]==0 for d in after),'last_date':last.isoformat()})
            origin=TRACKING_FROM
            while origin+timedelta(days=L)<=last:
                span=[origin+timedelta(days=i) for i in range(1,L+1)]
                actual=sum(sales[d] for d in span);censored=any(data[sku][d][1]==0 for d in span)
                past={d:v for d,v in sales.items() if d<=origin}
                for m in MODELS:
                    pred=sum(q for _,q in self.predict_path(sku,m,past,origin,L))
                    windows.append({'sku':sku,'origin':origin.isoformat(),'model':m,'lead_days':L,'forecast':pred,'actual':actual,'censored':censored})
                origin+=timedelta(days=TRACKING_STEP)
        def summary(ws):
            ws=[w for w in ws if not w['censored']];act=sum(w['actual'] for w in ws)
            if not ws:return {'windows':0,'MAE':None,'WAPE':None,'bias':None}
            err=[w['forecast']-w['actual'] for w in ws]
            return {'windows':len(ws),'MAE':float(np.mean(np.abs(err))),'WAPE':float(np.sum(np.abs(err))/act) if act else None,'bias':float(np.sum(err)/act) if act else None}
        by_model=[{'model':m,**summary([w for w in windows if w['model']==m])} for m in MODELS]
        for s in skus:s['MAE']={m:summary([w for w in windows if w['model']==m and w['sku']==s['sku']])['MAE'] for m in MODELS}
        return {'from':TRACKING_FROM.isoformat(),'step_days':TRACKING_STEP,'windows_total':len(windows)//len(MODELS),
          'windows_censored':sum(w['censored'] for w in windows)//len(MODELS),'by_model':by_model,'by_sku':skus,
          'notice':'Mide con los datos importados después del 09/10/2026. Si esos datos son sintéticos, es una demostración, no evidencia de desempeño.'}
    def import_csv(self,text):
        if not isinstance(text,str):raise ValueError('El campo csv debe ser texto')
        reader=csv.DictReader(io.StringIO(text.lstrip('\ufeff')))
        required={'sku','date','sales_qty','ending_stock_balance'}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):raise ValueError('Columnas requeridas: '+', '.join(sorted(required)))
        rows=[];seen=set()
        for r in reader:
            if len(rows)>=20000:raise ValueError('Máximo 20.000 filas por importación')
            # line_num es la línea física del archivo; la cabecera es la línea 1.
            try:
                if None in r or any(r.get(k) in (None,'') for k in required):raise ValueError('número de columnas incorrecto o valores vacíos')
                sku=r['sku'];d=date.fromisoformat(r['date']).isoformat()
                if sku not in self.catalog:raise ValueError('SKU nuevo requiere catálogo y reentrenamiento')
                if (sku,d) in seen:raise ValueError('Filas duplicadas en el archivo')
                seen.add((sku,d));rows.append((sku,d,finite(r['sales_qty']),finite(r['ending_stock_balance'])))
            except ValueError as e:raise ValueError(f'Línea {reader.line_num}: {e}') from None
        if not rows:raise ValueError('Archivo sin datos')
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            for sku in {r[0] for r in rows}:
                last=c.execute('SELECT MAX(date) FROM daily WHERE sku=?',(sku,)).fetchone()[0]
                incoming=sorted(r[1] for r in rows if r[0]==sku)
                expected=date.fromisoformat(last)+timedelta(days=1)
                for d in incoming:
                    if d!=expected.isoformat():raise ValueError('Los nuevos días deben ser consecutivos y posteriores al histórico por SKU')
                    expected+=timedelta(days=1)
            c.executemany('INSERT INTO daily VALUES(?,?,?,?)',rows)
            c.execute('INSERT INTO imports(created,rows,sha256) VALUES(?,?,?)',(now(),len(rows),hashlib.sha256(text.encode()).hexdigest()))
        return {'imported_rows':len(rows),'models_retrained':False}
    def history(self):
        with self.connect() as c:return [{'id':i,'created':d,**json.loads(p)} for i,d,p in c.execute('SELECT id,created,payload FROM forecasts ORDER BY id DESC LIMIT 100')]
