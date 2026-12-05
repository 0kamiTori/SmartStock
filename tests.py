import unittest,tempfile,shutil,json,threading,urllib.request,urllib.error
from pathlib import Path
import numpy as np
from core import Store,predict,features
from app import make_handler,ThreadingHTTPServer

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        for d in ['data','models']:shutil.copytree(Path(__file__).parent/d,self.root/d)
        self.s=Store(self.root)
        # 0.3.0: las rutas /api exigen sesión. Usuario de prueba con el rol más alto.
        self.s.auth.create_user('prueba','Usuario de prueba','aprobador','clave-de-prueba-1')
        self.cookie='ss_session='+self.s.auth.login('prueba','clave-de-prueba-1')[0]
    def tearDown(self):self.tmp.cleanup()
    def test_products(self):self.assertEqual(len(self.s.products()),12)
    def test_four_models_finite(self):
        for m in ['ridge','decision_tree','random_forest','mean_28']:
            r=self.s.forecast('SKU-1001',m);self.assertEqual(len(r['days']),30)
            self.assertTrue(all(np.isfinite(x['units']) and x['units']>=0 for x in r['days']))
            self.assertEqual(r['origin'],'2026-10-09')
    def test_baseline_is_fixed(self):
        r=self.s.forecast('SKU-1001');self.assertEqual(len(set(x['units'] for x in r['days'])),1)
    def test_history_is_append_only(self):
        self.s.forecast('SKU-1001');self.s.forecast('SKU-1001');self.assertEqual(len(self.s.history()),2)
    def test_pending_reduces_reorder(self):
        a=self.s.forecast('SKU-1001');b=self.s.forecast('SKU-1001',pending=100)
        self.assertLessEqual(b['suggested_order'],a['suggested_order'])
        self.assertEqual(a['conditional_depletion_date'],b['conditional_depletion_date'])
    def test_safety_multiplier_in_order(self):
        # 0.1.2: pedido = techo(consumo en plazo + 1,25 × SS del catálogo − stock − pendientes)
        import math,core
        self.assertEqual(core.SAFETY_MULTIPLIER,1.25)
        for sku in [p['sku'] for p in self.s.products()]:
            r=self.s.forecast(sku)
            self.assertEqual(r['safety_multiplier'],1.25)
            self.assertAlmostEqual(r['safety_stock'],1.25*r['safety_stock_catalog'])
            self.assertEqual(r['suggested_order'],max(0,math.ceil(r['lead_consumption']+1.25*r['safety_stock_catalog']-r['stock'])))
    def test_tracking_empty_then_no_leak(self):
        # Sin días posteriores al 09/10/2026 no hay ventanas.
        self.assertEqual(self.s.tracking()['windows_total'],0)
        before={(m,sku):self.s.forecast(sku,m)['lead_consumption'] for m in ['mean_28','random_forest'] for sku in ['SKU-1001','SKU-1007']}
        demo=(Path(__file__).parent/'data/demo/ventas_sinteticas_2026-10-10_a_2026-12-03.csv').read_text(encoding='utf-8')
        self.s.import_csv(demo);r=self.s.tracking()
        self.assertGreater(r['windows_total'],0);self.assertEqual([m['model'] for m in r['by_model']],['mean_28','ridge','decision_tree','random_forest'])
        self.assertTrue(all(np.isfinite(m['MAE']) and m['windows']>0 for m in r['by_model']))
        # Sin fuga: la ventana con corte 09/10 debe coincidir con el pronóstico hecho ANTES de importar las ventas futuras.
        import core
        for (m,sku),v in before.items():
            hist={}
            with self.s.connect() as c:
                for d,s in c.execute('SELECT date,sales FROM daily WHERE sku=?',(sku,)):hist[core.date.fromisoformat(d)]=s
            L=int(self.s.leads[sku]);past={d:s for d,s in hist.items() if d<=core.TRACKING_FROM}
            self.assertAlmostEqual(sum(q for _,q in self.s.predict_path(sku,m,past,core.TRACKING_FROM,L)),v,places=9)
    def test_import_and_forecast(self):
        r=self.s.import_csv('sku,date,sales_qty,ending_stock_balance\nSKU-1001,2026-10-10,12,100\n')
        self.assertEqual(r['imported_rows'],1);self.assertEqual(self.s.forecast('SKU-1001')['origin'],'2026-10-10')
    def test_atomic_rejection(self):
        with self.assertRaises(ValueError):self.s.import_csv('sku,date,sales_qty,ending_stock_balance\nSKU-1001,2026-10-10,12,100\nSKU-1002,2026-10-12,12,100\n')
        self.assertEqual(self.s.forecast('SKU-1001')['origin'],'2026-10-09')
    def test_invalid_inputs(self):
        for data in ['sku,date,sales_qty,ending_stock_balance\nSKU-1001,2026-10-10,nan,3\n','sku,date,sales_qty,ending_stock_balance\nSKU-1001,2026-10-09,1,3\n','sku,date,sales_qty,ending_stock_balance\nX,2026-10-10,1,3\n']:
            with self.assertRaises(ValueError):self.s.import_csv(data)
        for value in [-1,float('inf')]:
            with self.assertRaises(ValueError):self.s.forecast('SKU-1001',pending=value)
    def test_saved_model_predictions(self):
        fixture=json.loads((self.root/'data/prediction_checks.json').read_text())
        for case in fixture:
            self.assertAlmostEqual(predict(self.s.models[case['model']],case['inputs']),case['expected'],places=8)
    def test_import_rejects_non_text(self):
        for value in [5,None,['x']]:
            with self.assertRaises(ValueError):self.s.import_csv(value)
    def test_import_incomplete_row_names_line(self):
        with self.assertRaisesRegex(ValueError,'Línea 3'):
            self.s.import_csv('sku,date,sales_qty,ending_stock_balance\nSKU-1001,2026-10-10,1,3\nSKU-1001,2026-10-11\n')
        self.assertEqual(self.s.forecast('SKU-1001')['origin'],'2026-10-09')
    def test_forecast_rejects_bad_types(self):
        for kw in [{'pending':True},{'model':['ridge']}]:
            with self.assertRaises(ValueError):self.s.forecast('SKU-1001',**kw)
        with self.assertRaises(ValueError):self.s.forecast(1001)
    def test_http_robustness(self):
        import http.client
        http_srv=ThreadingHTTPServer(('127.0.0.1',0),make_handler(self.s));t=threading.Thread(target=http_srv.serve_forever,daemon=True);t.start()
        try:
            def call(method,path,body=None,host=None):
                c=http.client.HTTPConnection('127.0.0.1',http_srv.server_port)
                headers={'Content-Type':'application/json','Cookie':self.cookie}
                if host:headers['Host']=host
                c.request(method,path,body=None if body is None else json.dumps(body),headers=headers)
                r=c.getresponse();r.read();c.close();return r.status
            for body in [{'csv':5},{'csv':None},{'sku':'SKU-1001','pending_receipts':True},{'sku':['SKU-1001']}]:
                path='/api/import' if 'csv' in body else '/api/forecast'
                self.assertEqual(call('POST',path,body),400,body)
            for path in ['/','/api/products','/api/history','/api/export','/api/metrics','/api/tracking']:
                self.assertEqual(call('GET',path,host='atacante.example'),403,path)
                self.assertEqual(call('GET',path),200,path)
        finally:http_srv.shutdown();http_srv.server_close();t.join()
    def test_http(self):
        http=ThreadingHTTPServer(('127.0.0.1',0),make_handler(self.s));t=threading.Thread(target=http.serve_forever,daemon=True);t.start()
        try:
            base=f'http://127.0.0.1:{http.server_port}'
            ck={'Cookie':self.cookie}
            self.assertEqual(len(json.load(urllib.request.urlopen(urllib.request.Request(base+'/api/products',headers=ck)))),12)
            req=urllib.request.Request(base+'/api/forecast',data=json.dumps({'sku':'SKU-1001'}).encode(),headers={'Content-Type':'application/json',**ck})
            self.assertEqual(len(json.load(urllib.request.urlopen(req))['days']),30)
            req=urllib.request.Request(base+'/api/forecast',data=b'{}',headers={'Content-Type':'application/json','Origin':'https://example.com',**ck})
            with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(req)
            self.assertEqual(e.exception.code,403)
            self.assertIn('Pronóstico por producto',urllib.request.urlopen(base).read().decode())
        finally:http.shutdown();http.server_close();t.join()

if __name__=='__main__':unittest.main(verbosity=2)
