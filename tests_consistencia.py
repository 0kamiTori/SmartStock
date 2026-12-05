"""Consistencia entre entrenamiento e inferencia. Ejecutar: python tests_consistencia.py

Solo inferencia: no reentrena, no lee el test original y no modifica models/ ni data/.
Comprueba que (1) core.features reconstruye las variables preparadas, (2) el pronóstico
recursivo de la app coincide con el del script de entrenamiento y (3) los modelos activos
reproducen las métricas de validación publicadas en data/metrics.json.
"""
import sys, json, shutil, tempfile, unittest
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
PREP = ROOT / 'training' / 'datos_preparados'
sys.path.insert(0, str(ROOT / 'training'))
import core
from entrenar_primer_modelo import recursive_forecast

LEARNED = ['ridge', 'decision_tree', 'random_forest']
ORIGIN = pd.Timestamp('2026-08-10')  # fin del entrenamiento de los modelos activos


class _Adapter:
    """Permite usar un modelo JSON de la app con recursive_forecast (interfaz DataFrame)."""
    def __init__(self, model): self.model = model
    def predict(self, frame): return np.array([core.predict(self.model, r) for r in frame.to_dict('records')])


class Consistencia(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.numeric = json.loads((PREP / 'config_modelado.json').read_text(encoding='utf-8'))['numeric_features']
        cls.series = pd.read_csv(PREP / 'serie_diaria_sku.csv', parse_dates=['date'])
        cls.train = pd.read_csv(PREP / 'train.csv', parse_dates=['target_date'])
        cls.valid = pd.read_csv(PREP / 'validation.csv', parse_dates=['target_date'])
        cls.models = {m: json.loads((ROOT / f'models/{m}.json').read_text(encoding='utf-8')) for m in LEARNED}

    def test_variables_coinciden_con_preparacion(self):
        hist = {s: {d.date(): v for d, v in g[['date', 'sales_qty']].dropna().itertuples(index=False)}
                for s, g in self.series.groupby('sku')}
        rows = pd.concat([self.train, self.valid], ignore_index=True)
        self.assertEqual(len(rows), 1095)
        worst = 0.0
        for r in rows.itertuples(index=False):
            day = r.target_date.date()
            f = core.features(r.sku, {d: v for d, v in hist[r.sku].items() if d < day}, day)
            worst = max(worst, max(abs(float(f[k]) - float(getattr(r, k))) for k in self.numeric))
        self.assertLess(worst, 1e-6)  # los CSV guardan ~9 decimales

    def test_metricas_publicadas_se_reproducen(self):
        published = {r['model']: r for r in json.loads((ROOT / 'data/metrics.json').read_text(encoding='utf-8'))['main_daily']}
        y = self.valid.target_sales_qty.to_numpy()
        for name, model in self.models.items():
            p = np.array([core.predict(model, {k: getattr(r, k) for k in ['sku', *self.numeric]})
                          for r in self.valid.itertuples(index=False)])
            e = p - y
            self.assertAlmostEqual(float(np.abs(e).mean()), published[name]['MAE'], places=9, msg=name)
            self.assertAlmostEqual(float(np.sqrt((e * e).mean())), published[name]['RMSE'], places=9, msg=name)

    def test_pronostico_recursivo_igual_al_entrenamiento(self):
        cut = self.series.loc[self.series.date.le(ORIGIN)]
        tmp = Path(tempfile.mkdtemp())
        try:
            for d in ['data', 'models']: shutil.copytree(ROOT / d, tmp / d)
            cut[['sku', 'date', 'sales_qty', 'ending_stock_balance']].assign(
                date=cut.date.dt.strftime('%Y-%m-%d')).to_csv(tmp / 'data/serie_diaria_sku.csv', index=False)
            store = core.Store(tmp)
            for name, model in self.models.items():
                ref = recursive_forecast(_Adapter(model), cut, ORIGIN, 30)
                for sku in sorted(store.catalog):
                    out = store.forecast(sku, name)
                    self.assertEqual(out['origin'], '2026-08-10')
                    app = np.array([d['units'] for d in out['days']])
                    expected = ref.loc[ref.sku == sku].sort_values('target_date').predicted_sales_qty.to_numpy()
                    np.testing.assert_allclose(app, expected, rtol=0, atol=1e-9, err_msg=f'{name} {sku}')
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
