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
    def test_http(self):
        http=ThreadingHTTPServer(('127.0.0.1',0),make_handler(self.s));t=threading.Thread(target=http.serve_forever,daemon=True);t.start()
        try:
            base=f'http://127.0.0.1:{http.server_port}'
            self.assertEqual(len(json.load(urllib.request.urlopen(base+'/api/products'))),12)
            req=urllib.request.Request(base+'/api/forecast',data=json.dumps({'sku':'SKU-1001'}).encode(),headers={'Content-Type':'application/json'})
            self.assertEqual(len(json.load(urllib.request.urlopen(req))['days']),30)
            req=urllib.request.Request(base+'/api/forecast',data=b'{}',headers={'Content-Type':'application/json','Origin':'https://example.com'})
            with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(req)
            self.assertEqual(e.exception.code,403)
            self.assertIn('Pronóstico por producto',urllib.request.urlopen(base).read().decode())
        finally:http.shutdown();http.server_close();t.join()

if __name__=='__main__':unittest.main(verbosity=2)
