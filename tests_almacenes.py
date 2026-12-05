"""Pruebas del módulo de almacenes y auditorías (0.2.0). Ejecutar: python tests_almacenes.py"""
import unittest,tempfile,shutil,json,threading,http.client
from pathlib import Path
from core import Store
from app import make_handler,ThreadingHTTPServer

class Almacenes(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        for d in ['data','models']:shutil.copytree(Path(__file__).parent/d,self.root/d)
        self.s=Store(self.root);self.w=self.s.wh
    def tearDown(self):self.tmp.cleanup()

    def count_all(self,aid,delta=lambda line:0):
        a=self.w.get(aid)
        with self.s.connect() as c:sys={(l,s):q for l,s,q in c.execute('SELECT location,sku,system_qty FROM audit_lines WHERE audit_id=?',(aid,))}
        return self.w.save_counts(aid,[{'location':x['location'],'sku':x['sku'],'counted':sys[(x['location'],x['sku'])]+delta(x)} for x in a['lines']])

    def test_seed_matches_history(self):
        o=self.w.overview();self.assertEqual([x['id'] for x in o['warehouses']],['ALM-BUC','ALM-FLO','ALM-GIR'])
        self.assertTrue(all(r['difference']==0 for r in self.w.reconciliation()))
        self.assertEqual(sum(x['skus'] for x in o['warehouses']),36)

    def test_seed_runs_once(self):
        Store(self.root)
        with self.s.connect() as c:self.assertEqual(c.execute('SELECT COUNT(*) FROM warehouses').fetchone()[0],3)

    def test_abc_classes(self):
        info=self.w.product_info();classes={x['abc'] for x in info.values()}
        self.assertTrue(classes<= {'A','B','C'} and 'A' in classes)
        top=max(info.values(),key=lambda x:x['value_window']);self.assertEqual(top['abc'],'A')

    def test_blind_audit_hides_system_until_close(self):
        a=self.w.create({'warehouse_id':'ALM-FLO','auditor':'Ana','scope':'all','blind':True})
        self.assertTrue(all(x['system_qty'] is None for x in a['lines']))
        self.count_all(a['id']);c=self.w.close(a['id'],False)
        self.assertTrue(all(x['system_qty'] is not None for x in c['lines']));self.assertEqual(c['summary']['ira'],1.0)

    def test_one_open_audit_per_warehouse(self):
        self.w.create({'warehouse_id':'ALM-GIR','auditor':'Ana'})
        with self.assertRaisesRegex(ValueError,'abierta'):self.w.create({'warehouse_id':'ALM-GIR','auditor':'Luis'})
        self.w.create({'warehouse_id':'ALM-FLO','auditor':'Luis'})   # otro almacén sí

    def test_validation(self):
        for bad in [{'warehouse_id':'ALM-GIR','auditor':''},{'warehouse_id':'ALM-GIR','auditor':'A','scope':'X'},{'warehouse_id':'ALM-GIR','auditor':'A','tolerance_pct':80},{'warehouse_id':'ALM-GIR','auditor':'A','blind':'si'}]:
            with self.assertRaises(ValueError):self.w.create(bad)
        with self.assertRaises(KeyError):self.w.create({'warehouse_id':'NO-EXISTE','auditor':'A'})
        a=self.w.create({'warehouse_id':'ALM-GIR','auditor':'A'});x=a['lines'][0]
        for q in [-1,float('nan'),True,'5']:
            with self.assertRaises(ValueError):self.w.save_counts(a['id'],[{'location':x['location'],'sku':x['sku'],'counted':q}])
        with self.assertRaises(ValueError):self.w.save_counts(a['id'],[{'location':'Z-99','sku':x['sku'],'counted':1}])
        with self.assertRaisesRegex(ValueError,'Faltan'):self.w.close(a['id'],False)
        with self.assertRaisesRegex(ValueError,'Aprobado'):self.w.close(a['id'],True,'')

    def test_ira_value_and_tolerance(self):
        a=self.w.create({'warehouse_id':'ALM-BUC','auditor':'Ana','scope':'all','tolerance_pct':0})
        first=a['lines'][0]['location'],a['lines'][0]['sku']
        self.count_all(a['id'],lambda x:-2 if (x['location'],x['sku'])==first else 0)
        s=self.w.close(a['id'],False)['summary']
        cost=self.w.product_info()[first[1]]['unit_cost']
        self.assertEqual(s['lines_ok'],s['lines']-1);self.assertAlmostEqual(s['value_shortage'],2*cost);self.assertEqual(s['value_surplus'],0)
        self.assertEqual(s['net_units'],-2);self.assertEqual(s['top_differences'][0]['sku'],first[1])

    def test_adjustments_update_bins_not_history(self):
        before=self.s.forecast('SKU-1001')['lead_consumption']
        with self.s.connect() as c:hist=c.execute('SELECT COUNT(*),SUM(stock) FROM daily').fetchone()
        a=self.w.create({'warehouse_id':'ALM-GIR','auditor':'Ana'});self.w.simulate(a['id']);c2=self.w.close(a['id'],True,'Jefe')
        diffs=[x for x in c2['lines'] if x['difference']]
        self.assertEqual(len(self.w.movements('ALM-GIR')),len(diffs))
        d=self.w.detail('ALM-GIR');qty={(x['location'],x['sku']):x['qty'] for x in d['items']}
        for x in c2['lines']:self.assertEqual(qty[(x['location'],x['sku'])],x['counted'])
        with self.s.connect() as c:self.assertEqual(c.execute('SELECT COUNT(*),SUM(stock) FROM daily').fetchone(),hist)
        self.assertEqual(self.s.forecast('SKU-1001')['lead_consumption'],before)
        if diffs:self.assertTrue(any(r['difference'] for r in self.w.reconciliation()))

    def test_close_without_adjustments_keeps_bins(self):
        before=self.w.detail('ALM-FLO')['items']
        a=self.w.create({'warehouse_id':'ALM-FLO','auditor':'Ana'});self.w.simulate(a['id']);self.w.close(a['id'],False)
        self.assertEqual(self.w.detail('ALM-FLO')['items'][0]['qty'],before[0]['qty']);self.assertEqual(self.w.movements(),[])

    def test_simulation_is_reproducible(self):
        a=self.w.create({'warehouse_id':'ALM-FLO','auditor':'Ana'});x=self.w.simulate(a['id'])
        self.assertTrue(all(l['simulated'] and l['counted'] is not None for l in x['lines']))
        self.assertEqual(self.w.simulate(a['id'])['lines'],x['lines'])   # no cambia lo ya contado

    def test_hash_chain_detects_tampering(self):
        for wid in ['ALM-FLO','ALM-GIR']:
            a=self.w.create({'warehouse_id':wid,'auditor':'Ana'});self.w.simulate(a['id']);c=self.w.close(a['id'],False)
        self.assertEqual(c['seq'],2);self.assertEqual(c['prev_hash'],self.w.get(1)['hash'])
        self.assertTrue(self.w.verify()['ok'])
        with self.s.connect() as cn:cn.execute('UPDATE audit_lines SET counted=counted+1 WHERE audit_id=1')
        v=self.w.verify();self.assertFalse(v['ok']);self.assertEqual(v['broken_at'],1)

    def test_void_and_closed_is_frozen(self):
        a=self.w.create({'warehouse_id':'ALM-FLO','auditor':'Ana'})
        self.assertEqual(self.w.void(a['id'],'Alcance equivocado')['status'],'anulada')
        with self.assertRaises(ValueError):self.w.simulate(a['id'])
        b=self.w.create({'warehouse_id':'ALM-FLO','auditor':'Ana'});self.w.simulate(b['id']);self.w.close(b['id'],False)
        with self.assertRaises(ValueError):self.w.save_counts(b['id'],[{'location':'x','sku':'y','counted':1}])
        self.assertEqual(self.w.verify()['audits'],1)

    def test_scope_filters(self):
        d=self.w.detail('ALM-BUC');a=self.w.create({'warehouse_id':'ALM-BUC','auditor':'A','scope':'A'})
        self.assertEqual(len(a['lines']),sum(x['abc']=='A' for x in d['items']))
        self.w.void(a['id'],'prueba');cat=d['categories'][0]
        b=self.w.create({'warehouse_id':'ALM-BUC','auditor':'A','scope':cat})
        self.assertEqual(len(b['lines']),sum(x['category']==cat for x in d['items']))

    def test_http_routes(self):
        srv=ThreadingHTTPServer(('127.0.0.1',0),make_handler(self.s));t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
        # 0.3.0: crea la auditoría un auditor y la cierra un aprobador distinto (separación de funciones).
        self.s.auth.create_user('auditora','Auditora','auditor','clave-de-prueba-1');self.s.auth.create_user('jefe','Jefe','aprobador','clave-de-prueba-2')
        aud='ss_session='+self.s.auth.login('auditora','clave-de-prueba-1')[0];jefe='ss_session='+self.s.auth.login('jefe','clave-de-prueba-2')[0];self.cookie=aud
        try:
            def call(method,path,body=None,host=None,origin=None):
                c=http.client.HTTPConnection('127.0.0.1',srv.server_port);h={'Content-Type':'application/json','Cookie':self.cookie}
                if host:h['Host']=host
                if origin:h['Origin']=origin
                c.request(method,path,body=None if body is None else json.dumps(body),headers=h);r=c.getresponse();data=r.read();c.close()
                return r.status,(json.loads(data) if r.getheader('Content-Type','').startswith('application/json') else data.decode())
            for path in ['/api/warehouses','/api/warehouses/ALM-BUC','/api/audits','/api/audits/verify','/api/movements','/api/reconciliation']:
                self.assertEqual(call('GET',path)[0],200,path);self.assertEqual(call('GET',path,host='atacante.example')[0],403,path)
            self.assertEqual(call('GET','/api/warehouses/NOPE')[0],404);self.assertEqual(call('GET','/api/audits/999')[0],404)
            st,a=call('POST','/api/audits',{'warehouse_id':'ALM-GIR','auditor':'Ana','scope':'all'});self.assertEqual(st,200)
            self.assertEqual(call('POST','/api/audits',{'warehouse_id':'ALM-GIR','auditor':'Ana'},origin='https://malo.example')[0],403)
            self.assertEqual(call('POST',f"/api/audits/{a['id']}/simulate",{})[0],200)
            self.assertEqual(call('POST',f"/api/audits/{a['id']}/close",{'apply_adjustments':True})[0],403)   # el auditor no puede cerrar
            self.cookie=jefe
            st,c=call('POST',f"/api/audits/{a['id']}/close",{'apply_adjustments':True,'approved_by':'Jefe'});self.assertEqual((st,c['status']),(200,'cerrada'))
            st,csvtext=call('GET',f"/api/audits/{a['id']}/export");self.assertEqual(st,200);self.assertIn(c['hash'],csvtext)
            self.assertEqual(call('POST',f"/api/audits/{a['id']}/close",{'apply_adjustments':False})[0],400)
            self.assertEqual(call('POST','/api/audits/1/counts',{'lines':'x'})[0],400)
        finally:srv.shutdown();srv.server_close();t.join()

if __name__=='__main__':unittest.main(verbosity=2)
