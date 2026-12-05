"""Fase 8 · Sensibilidad de la política de reposición (llegada el día L, objetivo 90 %).

Ejecutar desde la raíz del proyecto: python training/fase_08/simular_sensibilidad.py

Cambios frente a la fase 7 (confirmados por el usuario el 04/12/2026):
  * el pedido emitido al cierre del día t llega al inicio del día t+L (antes t+L+1);
  * objetivo de servicio de referencia: 90 % (tasa de servicio por unidades);
  * rejilla fina de k y revisión diaria o semanal (cada 7 días).
Reutiliza sin cambios las funciones de pronóstico y la fórmula de la fase 7
(lead_forecast, order_qty, load_context, check_parity). No cambia la app.
"""
import json, hashlib, sys, time, platform
from pathlib import Path
from datetime import timedelta
from multiprocessing import Pool
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
sys.path[:0] = [str(ROOT / 'training' / 'fase_07')]
import simular_politica as f7   # añade también la raíz y fase_06 al path
gen = f7.gen

MODELS = ['mean_28', 'random_forest']
K_VALUES = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0, 1.5, 2.0]
REVIEWS = {'diaria': 1, 'semanal': 7}
REPLICAS = 20
SEED_BASE = 8000
TARGET = 0.90


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def simulate_one(args):
    s_index, scenario, rep = args
    models, leads, cat, real, stock0 = f7.load_context()
    params = gen.calibrate(pd.read_csv(ROOT / 'training/datos_preparados/serie_diaria_sku.csv', parse_dates=['date']))
    demand = pd.DataFrame(gen.generate(params, scenario, rep, SEED_BASE + 100 * s_index + rep),
                          columns=['scenario', 'replica', 'sku', 'date', 'sales_qty'])
    rows = []
    for sku, g in demand.groupby('sku'):
        dem = g.sales_qty.to_numpy(float)
        L = leads[sku]; ss = float(cat.loc[sku, 'safety_stock']); mx = float(cat.loc[sku, 'max_stock'])
        for review_name, R in REVIEWS.items():
            for name in MODELS:
                for k in K_VALUES:
                    hist = dict(real[sku]); stock = stock0[sku]
                    arrivals = {}  # índice de día (0 = 10/10) -> unidades disponibles al inicio de ese día
                    m = dict(demand=0.0, sales=0.0, lost=0.0, stockout_days=0, on_hand_sum=0.0,
                             over_max_days=0, orders=0, units_ordered=0.0, days=0)
                    # Pedido al cierre del 09/10 (origen real, índice -1): llega el día índice L-1 = 09/10 + L.
                    q = f7.order_qty(f7.lead_forecast(hist, sku, name, models.get(name), f7.ORIGIN, L), k, ss, stock, 0.0)
                    if q > 0:
                        arrivals[L - 1] = arrivals.get(L - 1, 0) + q
                    for i in range(len(dem)):
                        stock += arrivals.pop(i, 0)
                        sold = min(dem[i], stock); lost = dem[i] - sold; stock -= sold
                        day = f7.ORIGIN + timedelta(days=i + 1)
                        hist[day] = sold  # la app solo ve ventas registradas
                        q = 0
                        if (i + 1) % R == 0:  # revisión diaria, o cada 7 días contando desde el origen
                            pending = float(sum(v for j, v in arrivals.items() if j > i))
                            q = f7.order_qty(f7.lead_forecast(hist, sku, name, models.get(name), day, L), k, ss, stock, pending)
                            if q > 0:
                                arrivals[i + L] = arrivals.get(i + L, 0) + q
                        if i >= f7.EVAL_FROM:
                            m['demand'] += dem[i]; m['sales'] += sold; m['lost'] += lost
                            m['stockout_days'] += int(lost > 0); m['on_hand_sum'] += stock
                            m['over_max_days'] += int(stock > mx)
                            m['orders'] += int(q > 0); m['units_ordered'] += q; m['days'] += 1
                    rows.append({'scenario': scenario, 'replica': rep, 'sku': sku, 'review': review_name,
                                 'model': name, 'k': k, **m})
    return rows


def main():
    started = time.time()
    protocol = json.loads((BASE / 'protocolo_fase08.json').read_text(encoding='utf-8'))
    for f, h in protocol['huellas'].items():
        assert sha(ROOT / f) == h, f'{f} distinto al congelado'
    ctx = f7.load_context()
    f7.check_parity(ctx)  # la fórmula sigue igual a la sugerencia de la app (k=1)
    tasks = [(i, s, r) for i, s in enumerate(gen.SCENARIOS) for r in range(REPLICAS)]
    with Pool(min(32, len(tasks))) as pool:
        rows = [row for part in pool.map(simulate_one, tasks) for row in part]
    d = pd.DataFrame(rows)
    cat = ctx[2]
    d['avg_on_hand'] = d.on_hand_sum / d.days
    d['inventory_value'] = d.avg_on_hand * d.sku.map(cat.unit_cost)
    d['ordering_cost'] = d.orders * d.sku.map(cat.ordering_cost)
    d.to_csv(BASE / 'simulacion_por_sku.csv', index=False)

    keys = ['scenario', 'review', 'model', 'k']
    rep = d.groupby(keys + ['replica']).agg(
        demand=('demand', 'sum'), sales=('sales', 'sum'), lost=('lost', 'sum'),
        stockout_days=('stockout_days', 'sum'), sku_days=('days', 'sum'),
        avg_on_hand=('avg_on_hand', 'sum'), inventory_value=('inventory_value', 'sum'),
        orders=('orders', 'sum'), ordering_cost=('ordering_cost', 'sum'), over_max_days=('over_max_days', 'sum')).reset_index()
    rep['fill_rate'] = rep.sales / rep.demand
    rep['stockout_day_rate'] = rep.stockout_days / rep.sku_days
    rep['over_max_rate'] = rep.over_max_days / rep.sku_days
    out = []
    for key, g in rep.groupby(keys):
        row = dict(zip(keys, key))
        for col in ['fill_rate', 'lost', 'stockout_day_rate', 'avg_on_hand', 'inventory_value', 'orders', 'ordering_cost', 'over_max_rate']:
            row[col] = float(g[col].mean())
            row[col + '_p2.5'] = float(g[col].quantile(0.025)); row[col + '_p97.5'] = float(g[col].quantile(0.975))
        out.append(row)
    res = pd.DataFrame(out)
    res.to_csv(BASE / 'curva_servicio_inventario.csv', index=False)

    # Servicio por SKU (media entre réplicas) para ver si el 90 % agregado esconde SKU por debajo.
    sku = d.groupby(keys + ['sku']).agg(demand=('demand', 'sum'), sales=('sales', 'sum')).reset_index()
    sku['fill_rate'] = sku.sales / sku.demand
    sku.to_csv(BASE / 'servicio_por_sku.csv', index=False)

    lectura = {}
    for (review, model), g in res.groupby(['review', 'model']):
        k_media = [k for k in K_VALUES if (g[g.k == k].fill_rate >= TARGET).all() and len(g[g.k == k]) == 3]
        k_robusto = [k for k in K_VALUES if (g[g.k == k]['fill_rate_p2.5'] >= TARGET).all() and len(g[g.k == k]) == 3]
        lectura[f'{review}|{model}'] = {
            'k_min_media_90_tres_escenarios': min(k_media) if k_media else None,
            'k_min_robusto_90_tres_escenarios': min(k_robusto) if k_robusto else None}
    summary = {'lectura_objetivo_90': lectura, 'paridad_con_app': True, 'filas_por_sku': len(d),
               'python': platform.python_version(), 'numpy': np.__version__, 'pandas': pd.__version__,
               'segundos': round(time.time() - started, 1)}
    (BASE / 'resumen_fase08.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
