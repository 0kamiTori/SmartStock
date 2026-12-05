"""Inferencia y escenarios de inventario. No ajusta modelos sobre el test."""
import json, math, hashlib, sqlite3, csv, io
from pathlib import Path
from datetime import date, timedelta, datetime, timezone
from contextlib import contextmanager
import numpy as np

MODELS={'mean_28':'Promedio de 28 días','ridge':'Ridge','decision_tree':'Árbol de regresión','random_forest':'Bosque aleatorio'}
# Multiplicador del stock de seguridad del catálogo (0.1.2). Elegido en training/fase_09 para 90 % de
# servicio en cada SKU con pedidos cada 3-5 días y llegada en el día del plazo. Antes (0.1.1): 1.0.
SAFETY_MULTIPLIER=1.25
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

class Store:
    def __init__(self,root):
        self.root=Path(root);(self.root/'runtime').mkdir(exist_ok=True)
        self.db=self.root/'runtime/inventario.sqlite3'
        self.models={n:json.loads((self.root/f'models/{n}.json').read_text(encoding='utf-8')) for n in MODELS if n!='mean_28'}
        self.versions={n:hashlib.sha256((self.root/f'models/{n}.json').read_bytes()).hexdigest() for n in self.models}
        self.versions['mean_28']='mean28-fixed-origin-v1'
        with self.connect() as c:
            c.executescript('CREATE TABLE IF NOT EXISTS daily(sku TEXT,date TEXT,sales REAL,stock REAL,PRIMARY KEY(sku,date)); CREATE TABLE IF NOT EXISTS forecasts(id INTEGER PRIMARY KEY,created TEXT,payload TEXT); CREATE TABLE IF NOT EXISTS imports(id INTEGER PRIMARY KEY,created TEXT,rows INTEGER,sha256 TEXT);')
            if not c.execute('SELECT COUNT(*) FROM daily').fetchone()[0]:
                rows=[]
                with (self.root/'data/serie_diaria_sku.csv').open(encoding='utf-8',newline='') as f:
                    for r in csv.DictReader(f):
                        if r['sales_qty'] and r['ending_stock_balance']:
                            rows.append((r['sku'],r['date'],finite(r['sales_qty']),finite(r['ending_stock_balance'])))
                c.executemany('INSERT INTO daily VALUES(?,?,?,?)',rows)
        with (self.root/'data/catalogo_parametros.csv').open(encoding='utf-8',newline='') as f:
            self.catalog={r['sku']:r for r in csv.DictReader(f)}
        self.leads=json.loads((self.root/'data/lead_times.json').read_text())
    @contextmanager
    def connect(self):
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
        mean=float(np.mean([history[origin-timedelta(days=i)] for i in range(28)]))
        days=[]
        for i in range(1,31):
            day=origin+timedelta(days=i)
            qty=mean if model=='mean_28' else predict(self.models[model],features(sku,history,day))
            history[day]=qty;days.append({'date':day.isoformat(),'units':qty})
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
