"""Almacenes ficticios, inventario por ubicación y auditorías por conteo cíclico (versión 0.2.0).

Conceptos:
- Inventario por ubicación (bin_stock): cuántas unidades de cada SKU hay en cada ubicación de cada almacén.
  Se siembra una vez repartiendo el último saldo del histórico entre los almacenes ficticios.
- Auditoría: fotografía de las cantidades del sistema + conteo físico. Al cerrarla se calcula la exactitud
  del registro de inventario (IRA: % de líneas cuyo conteo coincide con el sistema dentro de la tolerancia)
  y el valor de las diferencias. Las auditorías cerradas forman una cadena SHA-256: si alguien altera una
  auditoría cerrada en la base, la verificación lo detecta.
- Ajuste: si quien aprueba lo pide, el inventario por ubicación pasa a la cantidad contada y queda un
  movimiento en el kárdex. El histórico de ventas que usan los modelos NO se modifica.
"""
import json,hashlib,random,math,csv,io
from datetime import date,timedelta
from core import now,finite

SCHEMA=('CREATE TABLE IF NOT EXISTS warehouses(id TEXT PRIMARY KEY,name TEXT,city TEXT,kind TEXT);'
 'CREATE TABLE IF NOT EXISTS bin_stock(warehouse_id TEXT,location TEXT,sku TEXT,qty REAL,PRIMARY KEY(warehouse_id,location,sku));'
 'CREATE TABLE IF NOT EXISTS audits(id INTEGER PRIMARY KEY,warehouse_id TEXT,created TEXT,auditor TEXT,scope TEXT,blind INTEGER,tolerance REAL,status TEXT,closed TEXT,approved_by TEXT,adjusted INTEGER,summary TEXT,seq INTEGER,prev_hash TEXT,hash TEXT);'
 'CREATE TABLE IF NOT EXISTS audit_lines(audit_id INTEGER,location TEXT,sku TEXT,system_qty REAL,counted REAL,note TEXT,simulated INTEGER,PRIMARY KEY(audit_id,location,sku));'
 'CREATE TABLE IF NOT EXISTS movements(id INTEGER PRIMARY KEY,created TEXT,warehouse_id TEXT,location TEXT,sku TEXT,delta REAL,qty_after REAL,reason TEXT,audit_id INTEGER);')
GENESIS='0'*64
STATUS_OPEN,STATUS_CLOSED,STATUS_VOID='abierta','cerrada','anulada'

def text(v,name,maxlen=80,required=True):
    if v is None and not required:return ''
    if not isinstance(v,str) or (required and not v.strip()) or len(v.strip())>maxlen:
        raise ValueError(f'{name} debe ser texto de 1 a {maxlen} caracteres' if required else f'{name} admite hasta {maxlen} caracteres')
    return v.strip()

class Warehouses:
    def __init__(self,store,seed=True):
        self.s=store;self.cfg=json.loads((store.root/'data/almacenes.json').read_text(encoding='utf-8'))
        stocks={p['sku']:p['stock'] for p in store.products()} if seed else {}   # antes de abrir la transacción (SQLite no admite dos escrituras a la vez)
        with store.connect() as c:
            if store.database_url:c.execute('SELECT pg_advisory_xact_lock(?)',(20261206,))
            c.executescript(SCHEMA)
            # 0.3.0: usuario (login) que creó la auditoría, para la separación de funciones.
            cols=[r[0] for r in c.execute("SELECT column_name FROM information_schema.columns WHERE table_name='audits'")] if store.database_url else [r[1] for r in c.execute('PRAGMA table_info(audits)')]
            if 'created_by' not in cols:c.execute('ALTER TABLE audits ADD COLUMN created_by TEXT')
            if seed and stocks and not c.execute('SELECT COUNT(*) FROM warehouses').fetchone()[0]:self._seed(c,stocks)

    def _seed(self,c,stocks):
        whs=self.cfg['almacenes'];skus=sorted(stocks)
        for w in whs:c.execute('INSERT INTO warehouses VALUES(?,?,?,?)',(w['id'],w['nombre'],w['ciudad'],w['tipo']))
        rows=[]
        for i,sku in enumerate(skus):
            total=int(round(stocks[sku]));rest=total
            for w in whs[1:]:
                q=int(math.floor(total*w['participacion']));rest-=q
                a=w['pasillos'];rows.append((w['id'],f'{a[i%len(a)]}-{i//len(a)+1:02d}-N{i%3+1}',sku,float(q)))
            a=whs[0]['pasillos'];picking=int(math.ceil(rest*0.7))   # principal: 70 % en picking y 30 % en reserva
            rows.append((whs[0]['id'],f'{a[i%len(a)]}-{i//len(a)+1:02d}-N{i%3+1}',sku,float(picking)))
            rows.append((whs[0]['id'],f'{a[(i+1)%len(a)]}-{i//len(a)+6:02d}-N{i%3+1}',sku,float(rest-picking)))
        c.executemany('INSERT INTO bin_stock VALUES(?,?,?,?)',rows)

    # ---------- información de producto ----------
    def product_info(self):
        """ABC por valor consumido, consumo medio de 28 días y saldo del histórico por SKU."""
        with self.s.connect() as c:rows=c.execute('SELECT sku,date,sales,stock FROM daily ORDER BY sku,date').fetchall()
        by={}
        for sku,d,sales,stock in rows:by.setdefault(sku,[]).append((date.fromisoformat(d),sales,stock))
        abc=self.cfg['abc'];info={}
        for sku,h in by.items():
            last=h[-1][0];cost=finite(self.s.catalog[sku]['unit_cost'])
            v=sum(x[1] for x in h if x[0]>last-timedelta(days=abc['dias_ventana']))*cost
            m28=[x[1] for x in h if x[0]>last-timedelta(days=28)]
            info[sku]={'sku':sku,'product_name':self.s.catalog[sku]['product_name'],'category':self.s.catalog[sku]['category'],'unit_cost':cost,
                       'value_window':v,'mean28':sum(m28)/len(m28) if m28 else 0.0,'stock_history':h[-1][2],'last_date':last.isoformat(),'lead_days':int(self.s.leads[sku])}
        total=sum(x['value_window'] for x in info.values()) or 1.0;acc=0.0
        for x in sorted(info.values(),key=lambda x:-x['value_window']):
            acc+=x['value_window'];share=acc/total
            x['abc']='A' if share<=abc['umbral_A']+1e-12 or acc==x['value_window'] else 'B' if share<=abc['umbral_B']+1e-12 else 'C'
        return info

    def _last_counts(self,c):
        """Fecha del último conteo cerrado por (almacén, ubicación, SKU)."""
        out={}
        for w,loc,sku,closed in c.execute("SELECT a.warehouse_id,l.location,l.sku,a.closed FROM audit_lines l JOIN audits a ON a.id=l.audit_id WHERE a.status='cerrada' ORDER BY a.closed"):
            out[(w,loc,sku)]=closed[:10]
        return out

    def _due(self,abc_class,last,today):
        if not last:return True,None
        nxt=date.fromisoformat(last)+timedelta(days=self.cfg['frecuencia_conteo_dias'][abc_class])
        return nxt<=today,nxt.isoformat()

    def overview(self):
        info=self.product_info();today=date.fromisoformat(max(x['last_date'] for x in info.values()))
        with self.s.connect() as c:
            whs=c.execute('SELECT id,name,city,kind FROM warehouses ORDER BY id').fetchall()
            stock=c.execute('SELECT warehouse_id,location,sku,qty FROM bin_stock').fetchall()
            audits=c.execute('SELECT id,warehouse_id,status,closed,summary FROM audits ORDER BY id').fetchall()
            last=self._last_counts(c)
        totals={}
        for w,loc,sku,q in stock:totals[sku]=totals.get(sku,0)+q
        risk={s for s,q in totals.items() if info[s]['mean28']>0 and q/info[s]['mean28']<info[s]['lead_days']}
        out=[]
        for wid,name,city,kind in whs:
            rows=[r for r in stock if r[0]==wid]
            closed=[a for a in audits if a[1]==wid and a[2]==STATUS_CLOSED]
            opened=[a[0] for a in audits if a[1]==wid and a[2]==STATUS_OPEN]
            lc=json.loads(closed[-1][4]) if closed else None
            out.append({'id':wid,'name':name,'city':city,'kind':kind,'locations':len({r[1] for r in rows}),'skus':len({r[2] for r in rows}),
                        'units':sum(r[3] for r in rows),'value':sum(r[3]*info[r[2]]['unit_cost'] for r in rows),
                        'open_audit':opened[0] if opened else None,'audits_closed':len(closed),
                        'last_audit':{'id':closed[-1][0],'closed':closed[-1][3],'ira':lc['ira'],'value_accuracy':lc['value_accuracy']} if closed else None,
                        'due_lines':sum(self._due(info[r[2]]['abc'],last.get((wid,r[1],r[2])),today)[0] for r in rows),
                        'skus_at_risk':len({r[2] for r in rows}&risk)})
        return {'as_of':today.isoformat(),'warehouses':out,'notice':self.cfg['nota'],
                'abc_rule':self.cfg['abc']['explicacion'],'count_rule':self.cfg['frecuencia_conteo_dias']['explicacion']}

    def detail(self,wid):
        info=self.product_info();today=date.fromisoformat(max(x['last_date'] for x in info.values()))
        with self.s.connect() as c:
            w=c.execute('SELECT id,name,city,kind FROM warehouses WHERE id=?',(wid,)).fetchone()
            if not w:raise KeyError('Almacén no encontrado')
            rows=c.execute('SELECT location,sku,qty FROM bin_stock WHERE warehouse_id=? ORDER BY location,sku',(wid,)).fetchall()
            all_stock=c.execute('SELECT sku,qty FROM bin_stock').fetchall();last=self._last_counts(c)
        totals={}
        for sku,q in all_stock:totals[sku]=totals.get(sku,0)+q
        items=[]
        for loc,sku,q in rows:
            i=info[sku];due,nxt=self._due(i['abc'],last.get((wid,loc,sku)),today)
            cov=totals[sku]/i['mean28'] if i['mean28']>0 else None
            items.append({'location':loc,'sku':sku,'product_name':i['product_name'],'category':i['category'],'abc':i['abc'],'qty':q,'value':q*i['unit_cost'],
                          'last_count':last.get((wid,loc,sku)),'next_count':nxt,'count_due':due,
                          'coverage_days':cov,'lead_days':i['lead_days'],'at_risk':cov is not None and cov<i['lead_days']})
        return {'id':w[0],'name':w[1],'city':w[2],'kind':w[3],'as_of':today.isoformat(),'items':items,
                'categories':sorted({x['category'] for x in items})}

    def reconciliation(self):
        info=self.product_info()
        with self.s.connect() as c:rows=c.execute('SELECT sku,qty FROM bin_stock').fetchall()
        t={}
        for sku,q in rows:t[sku]=t.get(sku,0)+q
        return [{'sku':s,'product_name':info[s]['product_name'],'abc':info[s]['abc'],'stock_history':info[s]['stock_history'],'stock_locations':t.get(s,0.0),
                 'difference':t.get(s,0.0)-info[s]['stock_history']} for s in sorted(info)]

    # ---------- auditorías ----------
    def create(self,data,user=None):
        # Con sesión, el auditor es el usuario autenticado (nombre y usuario quedan dentro de la huella al cerrar).
        wid=text(data.get('warehouse_id'),'warehouse_id',20)
        auditor=f"{user['name']} ({user['username']})" if user else text(data.get('auditor'),'Auditor')
        scope=text(data.get('scope','all'),'Alcance',40);blind=data.get('blind',True)
        if not isinstance(blind,bool):raise ValueError('blind debe ser verdadero o falso')
        tol=data.get('tolerance_pct',0)
        if isinstance(tol,bool) or not isinstance(tol,(int,float)) or not 0<=tol<=50:raise ValueError('La tolerancia debe estar entre 0 y 50 %')
        d=self.detail(wid);items=d['items']
        if scope=='due':items=[x for x in items if x['count_due']]
        elif scope in ('A','B','C'):items=[x for x in items if x['abc']==scope]
        elif scope in d['categories']:items=[x for x in items if x['category']==scope]
        elif scope!='all':raise ValueError('Alcance no válido: all, due, A, B, C o una categoría del almacén')
        if not items:raise ValueError('El alcance elegido no tiene líneas para contar')
        with self.s.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            if c.execute('SELECT COUNT(*) FROM audits WHERE warehouse_id=? AND status=?',(wid,STATUS_OPEN)).fetchone()[0]:
                raise ValueError('Ya hay una auditoría abierta en este almacén. Ciérrala o anúlala primero.')
            aid=c.execute('INSERT INTO audits(warehouse_id,created,auditor,scope,blind,tolerance,status,adjusted,created_by) VALUES(?,?,?,?,?,?,?,?,?)',
                          (wid,now(),auditor,scope,int(blind),float(tol),STATUS_OPEN,0,user['username'] if user else None)).lastrowid
            stock={(l,s):q for l,s,q in c.execute('SELECT location,sku,qty FROM bin_stock WHERE warehouse_id=?',(wid,))}
            c.executemany('INSERT INTO audit_lines VALUES(?,?,?,?,?,?,?)',[(aid,x['location'],x['sku'],stock[(x['location'],x['sku'])],None,'',0) for x in items])
        return self.get(aid)

    def _header(self,r):
        keys=['id','warehouse_id','created','auditor','scope','blind','tolerance_pct','status','closed','approved_by','adjusted','summary','seq','prev_hash','hash']
        h=dict(zip(keys,r));h['blind']=bool(h['blind']);h['adjusted']=bool(h['adjusted']);h['summary']=json.loads(h['summary']) if h['summary'] else None
        return h
    _COLS='id,warehouse_id,created,auditor,scope,blind,tolerance,status,closed,approved_by,adjusted,summary,seq,prev_hash,hash'

    def get(self,aid):
        if isinstance(aid,bool) or not isinstance(aid,int):raise ValueError('Identificador de auditoría no válido')
        info=self.product_info()
        with self.s.connect() as c:
            r=c.execute(f'SELECT {self._COLS} FROM audits WHERE id=?',(aid,)).fetchone()
            if not r:raise KeyError('Auditoría no encontrada')
            lines=c.execute('SELECT location,sku,system_qty,counted,note,simulated FROM audit_lines WHERE audit_id=? ORDER BY location,sku',(aid,)).fetchall()
            wname=c.execute('SELECT name FROM warehouses WHERE id=?',(r[1],)).fetchone()[0]
        h=self._header(r);h['warehouse_name']=wname;hide=h['status']==STATUS_OPEN and h['blind']
        h['lines']=[{'location':l,'sku':s,'product_name':info[s]['product_name'],'abc':info[s]['abc'],'unit_cost':info[s]['unit_cost'],
                     'system_qty':None if hide else sq,'counted':cq,'difference':None if hide or cq is None else cq-sq,
                     'difference_value':None if hide or cq is None else (cq-sq)*info[s]['unit_cost'],'note':n,'simulated':bool(sim)}
                    for l,s,sq,cq,n,sim in lines]
        h['progress']={'counted':sum(x['counted'] is not None for x in h['lines']),'total':len(h['lines'])}
        return h

    def list(self):
        with self.s.connect() as c:
            rows=c.execute(f'SELECT {self._COLS} FROM audits ORDER BY id DESC LIMIT 100').fetchall()
            prog={a:(n,k) for a,n,k in c.execute('SELECT audit_id,COUNT(*),COUNT(counted) FROM audit_lines GROUP BY audit_id')}
        out=[]
        for r in rows:
            h=self._header(r);h['progress']={'total':prog.get(h['id'],(0,0))[0],'counted':prog.get(h['id'],(0,0))[1]};out.append(h)
        return out

    def _open_lines(self,c,aid):
        r=c.execute('SELECT status FROM audits WHERE id=?',(aid,)).fetchone()
        if not r:raise KeyError('Auditoría no encontrada')
        if r[0]!=STATUS_OPEN:raise ValueError('La auditoría ya no está abierta')

    def save_counts(self,aid,lines):
        if not isinstance(lines,list) or not 0<len(lines)<=5000:raise ValueError('lines debe ser una lista de 1 a 5000 conteos')
        clean=[]
        for k,x in enumerate(lines,1):
            if not isinstance(x,dict):raise ValueError(f'Conteo {k}: se requiere un objeto')
            q=x.get('counted')
            if isinstance(q,bool) or not isinstance(q,(int,float)) or not math.isfinite(q) or q<0 or q>1e7:raise ValueError(f'Conteo {k}: cantidad no válida')
            clean.append((float(q),text(x.get('note'),'Nota',200,False),text(x.get('location'),'Ubicación',20),text(x.get('sku'),'SKU',20)))
        with self.s.connect() as c:
            self._open_lines(c,aid)
            for q,note,loc,sku in clean:
                if c.execute('UPDATE audit_lines SET counted=?,note=?,simulated=0 WHERE audit_id=? AND location=? AND sku=?',(q,note,aid,loc,sku)).rowcount!=1:
                    raise ValueError(f'{loc} / {sku} no pertenece a la auditoría')
        return self.get(aid)

    def simulate(self,aid):
        """Rellena las líneas sin contar con un conteo SINTÉTICO reproducible (para demostración)."""
        with self.s.connect() as c:
            self._open_lines(c,aid)
            for loc,sku,q in c.execute('SELECT location,sku,system_qty FROM audit_lines WHERE audit_id=? AND counted IS NULL',(aid,)).fetchall():
                rng=random.Random(f'auditoria-{aid}-{loc}-{sku}');u=rng.random()
                if u<0.65:d=0
                elif u<0.92:d=-rng.randint(1,max(1,round(q*0.06)))      # faltante: merma, error de despacho
                else:d=rng.randint(1,max(1,round(q*0.03)))              # sobrante: recepción no registrada
                c.execute('UPDATE audit_lines SET counted=?,note=?,simulated=1 WHERE audit_id=? AND location=? AND sku=?',(float(max(0,q+d)),'Conteo simulado (sintético)',aid,loc,sku))
        return self.get(aid)

    def void(self,aid,reason,user=None):
        reason=text(reason,'Motivo',200)
        with self.s.connect() as c:
            self._open_lines(c,aid)
            info={'void_reason':reason,'voided_by':f"{user['name']} ({user['username']})" if user else None}
            c.execute('UPDATE audits SET status=?,closed=?,summary=? WHERE id=? AND status=?',(STATUS_VOID,now(),json.dumps(info,ensure_ascii=False),aid,STATUS_OPEN))
        return self.get(aid)

    @staticmethod
    def summarize(lines,tol_pct,info):
        tol=tol_pct/100;n=len(lines);exact=0;by={k:{'lines':0,'exact':0} for k in 'ABC'};top=[]
        us=uc=vs=short=surplus=0.0
        for loc,sku,sq,cq in lines:
            cost=info[sku]['unit_cost'];d=cq-sq;ok=abs(d)<=tol*sq+1e-9;cls=info[sku]['abc']
            exact+=ok;by[cls]['lines']+=1;by[cls]['exact']+=ok;us+=sq;uc+=cq;vs+=sq*cost
            if d<0:short+=-d*cost
            else:surplus+=d*cost
            if d:top.append({'location':loc,'sku':sku,'difference':d,'difference_value':d*cost})
        top.sort(key=lambda x:-abs(x['difference_value']))
        return {'lines':n,'lines_ok':exact,'ira':exact/n if n else None,'units_system':us,'units_counted':uc,'net_units':uc-us,
                'value_system':vs,'value_shortage':short,'value_surplus':surplus,'value_net':surplus-short,
                'value_accuracy':1-(short+surplus)/vs if vs else None,
                'by_abc':{k:{**v,'ira':v['exact']/v['lines'] if v['lines'] else None} for k,v in by.items()},'top_differences':top[:5]}

    @staticmethod
    def _payload(h,lines):
        keys=['id','warehouse_id','created','auditor','scope','blind','tolerance','closed','approved_by','adjusted','summary','seq','prev_hash']
        return json.dumps({'header':dict(zip(keys,h)),'lines':[list(x) for x in lines]},sort_keys=True,ensure_ascii=False,separators=(',',':'))

    def close(self,aid,apply_adjustments,approved_by=None,user=None):
        if not isinstance(apply_adjustments,bool):raise ValueError('apply_adjustments debe ser verdadero o falso')
        if user:approver=f"{user['name']} ({user['username']})"
        else:approver=text(approved_by,'Aprobado por') if apply_adjustments else text(approved_by,'Aprobado por',80,False)
        info=self.product_info()
        with self.s.connect() as c:
            c.execute('BEGIN IMMEDIATE')          # serializa los cierres: la cadena de huellas no se bifurca
            self._open_lines(c,aid)
            if user and c.execute('SELECT created_by FROM audits WHERE id=?',(aid,)).fetchone()[0]==user['username']:
                raise ValueError('Separación de funciones: quien creó la auditoría no puede cerrarla ni aprobar sus ajustes. Debe hacerlo otro aprobador.')
            a=c.execute('SELECT warehouse_id,created,auditor,scope,blind,tolerance FROM audits WHERE id=?',(aid,)).fetchone()
            lines=c.execute('SELECT location,sku,system_qty,counted,note FROM audit_lines WHERE audit_id=? ORDER BY location,sku',(aid,)).fetchall()
            missing=sum(l[3] is None for l in lines)
            if missing:raise ValueError(f'Faltan {missing} líneas por contar')
            summary=self.summarize([l[:4] for l in lines],a[5],info)
            prev=c.execute("SELECT seq,hash FROM audits WHERE status='cerrada' ORDER BY seq DESC LIMIT 1").fetchone()
            seq,prev_hash=(prev[0]+1,prev[1]) if prev else (1,GENESIS);closed=now();summary_json=json.dumps(summary,ensure_ascii=False,sort_keys=True)
            h=hashlib.sha256(self._payload((aid,*a,closed,approver,int(apply_adjustments),summary_json,seq,prev_hash),lines).encode()).hexdigest()
            if apply_adjustments:
                for loc,sku,sq,cq,_ in lines:
                    cur=c.execute('SELECT qty FROM bin_stock WHERE warehouse_id=? AND location=? AND sku=?',(a[0],loc,sku)).fetchone()[0]
                    if cq!=cur:
                        c.execute('UPDATE bin_stock SET qty=? WHERE warehouse_id=? AND location=? AND sku=?',(cq,a[0],loc,sku))
                        c.execute('INSERT INTO movements(created,warehouse_id,location,sku,delta,qty_after,reason,audit_id) VALUES(?,?,?,?,?,?,?,?)',
                                  (closed,a[0],loc,sku,cq-cur,cq,f'Ajuste por auditoría #{aid} aprobado por {approver}',aid))
            if c.execute('UPDATE audits SET status=?,closed=?,approved_by=?,adjusted=?,summary=?,seq=?,prev_hash=?,hash=? WHERE id=? AND status=?',
                         (STATUS_CLOSED,closed,approver,int(apply_adjustments),summary_json,seq,prev_hash,h,aid,STATUS_OPEN)).rowcount!=1:
                raise ValueError('La auditoría cambió de estado durante el cierre')
        return self.get(aid)

    def verify(self):
        """Recalcula la cadena de huellas de las auditorías cerradas."""
        with self.s.connect() as c:
            rows=c.execute("SELECT id,warehouse_id,created,auditor,scope,blind,tolerance,closed,approved_by,adjusted,summary,seq,prev_hash,hash FROM audits WHERE status='cerrada' ORDER BY seq").fetchall()
            prev=GENESIS
            for r in rows:
                lines=c.execute('SELECT location,sku,system_qty,counted,note FROM audit_lines WHERE audit_id=? ORDER BY location,sku',(r[0],)).fetchall()
                ok=r[12]==prev and hashlib.sha256(self._payload(r[:13],lines).encode()).hexdigest()==r[13]
                if not ok:return {'ok':False,'audits':len(rows),'broken_at':r[0],'message':f'La auditoría #{r[0]} no coincide con su huella: fue modificada después del cierre.'}
                prev=r[13]
        return {'ok':True,'audits':len(rows),'broken_at':None,'last_hash':prev,'message':f'{len(rows)} auditorías cerradas verificadas: la cadena está íntegra.'}

    def export(self,aid):
        a=self.get(aid);o=io.StringIO();w=csv.writer(o)
        w.writerow(['auditoria',a['id'],'almacen',a['warehouse_name'],'estado',a['status'],'auditor',a['auditor'],'cierre',a['closed'] or '','huella',a['hash'] or ''])
        w.writerow(['ubicacion','sku','producto','abc','sistema','contado','diferencia','valor_diferencia','nota','simulado'])
        for x in a['lines']:w.writerow([x['location'],x['sku'],x['product_name'],x['abc'],x['system_qty'] if x['system_qty'] is not None else 'oculto',
                                        '' if x['counted'] is None else x['counted'],'' if x['difference'] is None else x['difference'],
                                        '' if x['difference_value'] is None else round(x['difference_value'],2),x['note'],int(x['simulated'])])
        return o.getvalue()

    def movements(self,wid=None):
        q='SELECT id,created,warehouse_id,location,sku,delta,qty_after,reason,audit_id FROM movements'+(' WHERE warehouse_id=?' if wid else '')+' ORDER BY id DESC LIMIT 200'
        with self.s.connect() as c:rows=c.execute(q,(wid,) if wid else ()).fetchall()
        return [dict(zip(['id','created','warehouse_id','location','sku','delta','qty_after','reason','audit_id'],r)) for r in rows]
